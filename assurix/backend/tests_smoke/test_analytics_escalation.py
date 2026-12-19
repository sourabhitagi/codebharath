from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
import sys

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed, tools_client
from app.main import create_app
from app.models import WorkflowStep, User, Delegation

START = datetime(2026, 12, 20, 4, 30)
URL = "/analytics/bottlenecks"
SCAN = "/system/escalation-scan"


@pytest.fixture
def client(tmp_path, monkeypatch):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "scan.db"))
    seed.seed(bind)
    calls, failures = [], set()

    def send(tool, payload):
        calls.append((tool, payload))
        if payload.get("purpose") in failures:
            failures.remove(payload["purpose"])
            raise httpx.ReadTimeout("test failure")
        return dict(tool=tool, ok=True, simulated=True, request_id=payload["request_id"],
                    idempotency_key=payload["idempotency_key"], message_id="MSG", po_id="PO")

    monkeypatch.setattr(tools_client, "send", send)
    with TestClient(create_app(bind)) as api:
        api.calls, api.failures = calls, failures
        yield api
    bind.dispose()


def waiting(api):
    r = api.post("/requests", json=dict(source_id="R001", quantity=1, vendor="V01",
                                         item="replacement laptop", estimated_cost=70000)).json()
    quote, budget, approval = r["steps"][:3]
    for step, actor, data in [(quote, "E06", {"quotes_received": 2}), (budget, "E04", {})]:
        result = api.post(f"/steps/{step['id']}/complete", json=dict(actor_id=actor, data=data))
        assert result.status_code == 200, result.text
    with Session(api.app.state.bind) as session, session.begin():
        step = session.get(WorkflowStep, approval["id"])
        step.ready_at = START
        step.sla_due = START + timedelta(hours=48)
    return approval["id"]


def scan(api, hours):
    result = api.post(SCAN, params={"now": (START + timedelta(hours=hours)).isoformat() + "Z"})
    assert result.status_code == 200, result.text
    return result.json()


def snapshot(api):
    with api.app.state.bind.connect() as conn:
        return {name: conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY rowid').all()
                for name in inspect(conn).get_table_names()}


def test_analytics_read_only(client):
    before = snapshot(client)
    result = client.get(URL).json()
    assert result["global"]["case_count"] == 300 and result["global"]["step_count"] == 2475
    assert result["global"]["wait_share"] == pytest.approx(0.980061, abs=0.000001)
    assert result["global"]["median_case_days"] == pytest.approx(5.565479, abs=0.000001)
    f = result["biggest_internal_bottleneck"]
    assert f["step"] == "Finance Head approval" and not f["external"]
    assert f["median_wait_hours"] == 63.437 and f["median_work_minutes"] == 16.8
    assert f["case_count"] == 75 and f["over_48h_count"] == 57
    assert f["over_48h_share"] == f["sla_breach_rate"] == 0.76
    delivery = next(r for r in result["steps"] if r["step"] == "Delivery")
    assert delivery["external"] and delivery["sla_breach_rate"] is None
    assert not result["live"]["waiting_approvals"]
    assert before == snapshot(client) and not client.calls


def test_metrics_respond_to_source_changes(client):
    with client.app.state.bind.begin() as conn:
        conn.exec_driver_sql("UPDATE past_cases SET wait_hours=48 WHERE step='Finance Head approval'")
        conn.exec_driver_sql("UPDATE past_cases SET wait_hours=98 WHERE step='Delivery'")
    result = client.get(URL).json()
    assert result["steps"][0]["external"]
    f = result["biggest_internal_bottleneck"]
    assert f["median_wait_hours"] == 48 and f["sla_breach_rate"] == 0


def test_scan_boundary_and_replay(client):
    sid = waiting(client)
    assert scan(client, 23.99)["reminders_sent"] == 0
    assert scan(client, 24)["reminders_sent"] == 1
    assert scan(client, 24)["reminders_sent"] == 0
    assert scan(client, 48)["escalations"] == 0
    result = scan(client, 49)
    assert result["escalations"] == 1 and result["rerouted"][0]["owner_id"] == "E08"
    assert scan(client, 49)["escalations"] == 0
    assert [(t, p["recipient"], p["purpose"]) for t, p in client.calls] == [
        ("notify", "E02", "reminder"), ("notify", "E08", "escalation")]
    detail = client.get("/requests/R001").json()
    assert detail["status"] == "WAITING_APPROVAL" and not detail["approvals"]
    assert detail["steps"][2]["original_owner_id"] == "E02"
    transitions = [(e["detail"]["from"], e["detail"]["to"]) for e in detail["audit"]
                   if e["action"] == "step_transition" and e["policy_code"] == "P-06"]
    assert transitions == [("WAITING_APPROVAL", "ESCALATED"), ("ESCALATED", "WAITING_APPROVAL")]
    assert not client.get("/inbox?user_id=E02").json()
    assert client.get("/inbox?user_id=E08").json()[0]["id"] == sid
    live = client.get(URL).json()["live"]
    assert live["escalations"] == live["reminders_sent"] == 1
    assert live["waiting_approvals"][0]["owner_id"] == "E08"
    deny = client.post(f"/steps/{sid}/approve", json={"actor_id": "E02", "reason": "old"})
    assert deny.status_code == 403


def test_manager_fallback_and_execution_notify(client):
    sid = waiting(client)
    result = scan(client, 24 * 15)
    assert result["rerouted"][0]["owner_id"] == "E05"
    assert result["rerouted"][0]["reason"] == "manager"
    result = client.post(f"/steps/{sid}/approve", json={"actor_id": "E05", "reason": "Reviewed"})
    assert result.status_code == 200 and result.json()["status"] == "EXECUTING"
    assert [t for t, p in client.calls] == ["notify", "notify", "email", "po"]
    assert client.calls[1][1]["recipient"] == "E01"
    assert client.calls[-1][1]["approved_by"] == ["E05"]


@pytest.mark.parametrize("case", ["wrong_scope", "on_leave", "requester"])
def test_unavailable_delegate(client, case):
    waiting(client)
    with Session(client.app.state.bind) as session, session.begin():
        if case == "wrong_scope":
            session.query(Delegation).filter_by(approver_id="E02").update({"scope": "finance_approval"})
        elif case == "on_leave":
            u = session.get(User, "E08")
            u.leave_start = u.leave_end = (START + timedelta(hours=49)).date()
        else:
            session.get(User, "E02").delegate_id = "E01"
            session.query(Delegation).filter_by(approver_id="E02").update({"delegate_id": "E01"})
    assert scan(client, 49)["rerouted"][0]["owner_id"] == "E05"


def test_no_safe_alternate(client):
    waiting(client)
    with Session(client.app.state.bind) as session, session.begin():
        user = session.get(User, "E02")
        user.delegate_id, user.manager_id = None, "E01"
    for _ in range(2):
        result = scan(client, 49)
        assert result["needs_human_review"] and result["escalations"] == 0
    detail = client.get("/requests/R001").json()
    assert not detail["approvals"] and detail["status"] == "WAITING_APPROVAL"
    assert sum(e["action"] == "escalation_unresolved" for e in detail["audit"]) == 1


@pytest.mark.parametrize("purpose,hours", [("reminder", 24), ("escalation", 49)])
def test_retry_notifications(client, purpose, hours):
    waiting(client)
    client.failures.add(purpose)
    assert scan(client, hours)["failed_notifications"]
    assert not scan(client, hours)["failed_notifications"]
    scan(client, hours)
    assert len(client.calls) == 2
    assert client.calls[0][1] == client.calls[1][1]
    assert not client.get("/requests/R001").json()["approvals"]


def test_concurrent_scan_and_no_cycle(client):
    waiting(client)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: scan(client, 49), range(2)))
    assert sum(r["escalations"] for r in results) == 1 and len(client.calls) == 1
    assert scan(client, 98)["rerouted"][0]["owner_id"] == "E05"
    assert scan(client, 147)["needs_human_review"]
    assert not client.get("/requests/R001").json()["approvals"]


def test_inactive_and_invalid_time(client):
    sid = waiting(client)
    assert client.post(SCAN, params={"now": "bad"}).status_code == 422
    assert client.post(f"/steps/{sid}/requestchanges", json={"actor_id": "E02", "reason": "edit"}).is_success
    assert scan(client, 72)["scanned"] == 0 and not client.calls