from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed, ai_adapter
from app.main import create_app
from app.models import Request, WorkflowStep
from app.services import audit, planner, reference_data
from app.services.state_machine import transition

R001 = dict(source_id="R001", item="replacement laptop", estimated_cost=70000, quantity=1,
            vendor="TechNova Systems", intent="purchase")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setattr(ai_adapter, "ROOT", tmp_path)
    bind = db.make_engine("sqlite:///" + str(tmp_path / "workflow.db"))
    seed.seed(bind)
    with TestClient(create_app(bind)) as c:
        yield c
    bind.dispose()


def submit(client, **values):
    result = client.post("/requests", json={**R001, **values})
    assert result.status_code == 200, result.text
    return result.json()


def test_r001_http(client):
    r = client.post("/requests/parse", json={"source_id": "R001"}, headers={"X-User-Id": "E09"})
    assert r.status_code == 200, r.text
    fields = r.json()
    assert fields["requester"]["id"] == "E01" and fields["request_date"] == "2026-11-03"
    assert fields["parsed_by"] == "fallback" and fields["missing_fields"] == []
    assert fields["item"] == "laptop" and fields["quantity"] == 1
    assert fields["estimated_cost"] == 70000 and fields["vendor"] == "TechNova Systems"
    parsed = client.get("/requests/R001").json()
    assert parsed["status"] == "PARSED" and not parsed["steps"] and parsed["request"]["amount"] is None
    result = submit(client)
    assert result["status"] == "IN_PROGRESS" and result["decision"] == "workflow_created"
    steps = result["steps"]
    assert [s["key"] for s in steps] == ["quote_collection", "budget_check", "approval_1",
                                         "po_execution", "delivery_confirmation", "close"]
    assert [s["owner_user_id"] for s in steps] == ["E13", "E11", "E05", None, "E01", None]
    assert [s["status"] for s in steps] == ["READY"] + ["PENDING"] * 5
    assert steps[2]["depends_on"] == [steps[0]["id"], steps[1]["id"]]
    assert result["policy"]["quotes_required"] == 2 and result["request"]["quotes_received"] == 0
    assert not result["approvals"] and not result["tool_calls"]
    assert len(client.get("/inbox?user_id=E13").json()) == 1
    assert len(client.get("/requests?status=IN_PROGRESS&requester_id=E01&intent=purchase").json()) == 1
    assert client.post("/requests", json=R001).status_code == 409
    assert client.post("/requests/parse", json={"source_id": "R001"}).status_code == 409
    assert client.get("/audit/R001").json()[-1]["detail"]["to"] == "READY"
    print("R001", [(s["key"], s["owner_user_id"], s["status"]) for s in steps])


def test_release_only_after_dependencies(client):
    steps = submit(client)["steps"]
    for i, owner in enumerate(["E13", "E11"]):
        with Session(client.app.state.bind) as session, audit.transaction(session):
            req = session.get(Request, "R001")
            req.quotes_received = 2
            step = session.get(WorkflowStep, steps[i]["id"])
            transition(step, "COMPLETED", session=session, actor=owner, reason="Fixture prerequisite")
            planner.release_ready(session, req, reference_data.load(session))
        if i == 0:
            assert len(client.get("/inbox?role=finance").json()) == 1
    result = client.get("/requests/R001").json()
    assert result["status"] == result["steps"][2]["status"] == "WAITING_APPROVAL"
    assert result["steps"][2]["sla_due"]
    assert not result["approvals"] and not result["tool_calls"]


@pytest.mark.parametrize("bad", [{"estimated_cost": None}, {"quantity": 0}, {"vendor": ""},
                                 {"item": " "}, {"urgent": True}])
def test_missing_fields_are_recoverable(client, bad):
    r = client.post("/requests", json={**R001, **bad})
    assert r.status_code == 422 and r.json()["error"] == "missing_information"
    detail = client.get("/requests/R001").json()
    assert detail["status"] == "PARSED" and not detail["steps"]
    assert detail["request"]["confirmed_json"] is None
    assert submit(client)["status"] == "IN_PROGRESS"


def test_vendor_holds(client, monkeypatch):
    from app import tools_client
    def notify(tool, payload):
        assert tool == "notify" and payload["purpose"] == "blocked_vendor_alert"
        return dict(ok=True, simulated=True, request_id=payload["request_id"], tool=tool,
                    message_id="alert", idempotency_key=payload["idempotency_key"])
    monkeypatch.setattr(tools_client, "send", notify)
    blocked = submit(client, source_id="R005", vendor="Apex IT Traders")
    assert blocked["status"] == "BLOCKED" and not blocked["steps"]
    assert [c["tool"] for c in blocked["tool_calls"]] == ["notify"]
    pending = submit(client, source_id="R004", vendor="V09", item="chairs", estimated_cost=32000)
    assert pending["status"] == "BLOCKED" and pending["policy"]["vendor_status"] == "pending_onboarding"
    assert pending["steps"][0]["key"] == "vendor_onboarding"
    assert pending["steps"][0]["status"] == "READY"
    assert all(s["status"] == "PENDING" for s in pending["steps"][1:])
    unknown = submit(client, vendor="Unknown Vendor")
    assert unknown["status"] == "BLOCKED" and not unknown["steps"]


def test_policy_branches(client):
    software = submit(client, source_id="R011", vendor="V04", item="software", estimated_cost=90000)
    assert software["steps"][2]["key"] == "security_review"
    assert software["steps"][2]["owner_user_id"] == "E08"
    with Session(client.app.state.bind) as session, session.begin():
        from datetime import date
        session.get(Request, "R020").request_date = date(2026, 11, 30)
    expensive = submit(client, source_id="R020", vendor="V06", item="press", estimated_cost=550000)
    steps = expensive["steps"]
    assert expensive["policy"]["budget_status"] == "within_budget"
    assert [s["key"] for s in steps[2:5]] == ["approval_1", "approval_2", "approval_3"]
    assert [s["owner_user_id"] for s in steps[2:5]] == ["E09", "E11", "E12"]
    assert steps[2]["original_owner_id"] == "E09"
    exception = submit(client, source_id="R022", vendor="V03", item="office setup", estimated_cost=500000)
    assert exception["policy"]["budget_status"] == "exception_required"
    assert [s["key"] for s in exception["steps"][2:5]] == [
        "budget_exception_approval", "approval_1", "approval_2"]
    assert exception["steps"][2]["owner_user_id"] == "E11"
    assert exception["steps"][2]["id"] in exception["steps"][3]["depends_on"]
    own = submit(client, source_id="R007", estimated_cost=65000)
    assert own["steps"][2]["owner_user_id"] == "E12"


def test_non_purchase(client):
    p = client.post("/requests", json={"source_id": "R014", "intent": "policy_question"}).json()
    assert not p["steps"] and p["status"] == "COMPLETED"
    assert p["matched_policies"][0]["code"] == "P-01"
    submit(client)
    follow = client.post("/requests", json={"source_id": "R031", "intent": "follow_up"}).json()
    assert follow["original_request_id"] == "R001" and not follow["steps"]


def test_ai_is_untrusted(client, monkeypatch):
    monkeypatch.setattr(ai_adapter, "_call", lambda *_: {**R001, "requester_id": "E12",
        "quotes_received": 10, "status": "APPROVED", "quotes_mentioned": 3})
    data = client.post("/requests/parse", json={"source_id": "R001"}).json()
    assert data["parsed_by"] == "ai" and data["requester"]["id"] == "E01"
    assert "status" not in data and "quotes_received" not in data
    for k in ("requester_id", "quotes_received", "status", "request_date"):
        assert client.post("/requests", json={**R001, k: "untrusted"}).status_code == 422
    assert submit(client)["request"]["quotes_received"] == 0


def test_fallback_and_manual_entry(client, monkeypatch):
    monkeypatch.setattr(ai_adapter, "_call", lambda *_: {**R001, "quantity": -1})
    for cost in ["Rs 70000", "70k", "₹70,000"]:
        r = client.post("/requests/parse", json={"raw_text": f"Buy one laptop for {cost} from TechNova Systems"})
        assert r.json()["estimated_cost"] == 70000 and r.json()["parsed_by"] == "fallback"
    assert len(client.get("/requests").json()) == 31
    def fail(*args):
        raise RuntimeError("offline")
    monkeypatch.setattr(ai_adapter, "_call", fail)
    for source, field in [("R015", "estimated_cost"), ("R013", "vendor"), ("R030", "quantity")]:
        result = client.post("/requests/parse", json={"source_id": source}).json()
        assert field in result["missing_fields"] and result[field] is None
    body = {**R001, "raw_text": "Please buy a laptop"}
    body.pop("source_id")
    assert client.post("/requests", json=body).status_code == 403
    created = client.post("/requests", json=body, headers={"X-User-Id": "E01"}).json()
    assert created["request_id"] == "R032" and created["request"]["requester_id"] == "E01"


def test_race(client):
    with ThreadPoolExecutor(2) as pool:
        codes = list(pool.map(lambda _: client.post("/requests", json=R001).status_code, range(2)))
    assert sorted(codes) == [200, 409]
    assert len(client.get("/requests/R001").json()["steps"]) == 6


def test_failure_rolls_back_plan(client):
    with client.app.state.bind.begin() as c:
        c.exec_driver_sql("""CREATE TRIGGER fail_plan BEFORE INSERT ON workflow_steps WHEN NEW.sequence=3
            BEGIN SELECT RAISE(ABORT,'test rollback'); END""")
    with TestClient(client.app, raise_server_exceptions=False) as errors:
        response = errors.post("/requests", json=R001)
        assert response.status_code == 500 and response.json()["error"] == "internal_error"
    detail = client.get("/requests/R001").json()
    assert detail["status"] == "SUBMITTED" and not detail["steps"] and not detail["audit"]