from datetime import timedelta
from pathlib import Path
import sys

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import ai_adapter, db, seed, tools_client
from app.main import create_app
from app.models import Request
from app.services.trap_detector import text_alerts


@pytest.fixture
def client(tmp_path, monkeypatch):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "traps.db"))
    seed.seed(bind)
    calls = []

    def send(tool, payload):
        calls.append((tool, payload))
        return dict(tool=tool, request_id=payload["request_id"], idempotency_key=payload["idempotency_key"],
                    ok=True, simulated=True, message_id="MSG", po_id="PO")

    monkeypatch.setattr(tools_client, "send", send)
    monkeypatch.setattr(ai_adapter, "ROOT", tmp_path)
    with TestClient(create_app(bind)) as c:
        c.calls = calls
        yield c
    bind.dispose()


def submit(client, rid, amount=22000, vendor="V03", item="desks", quantity=2):
    r = client.post("/requests", json=dict(source_id=rid, estimated_cost=amount, vendor=vendor,
                                            item=item, quantity=quantity))
    assert r.status_code == 200, r.text
    return r.json()


def detail(client, rid):
    return client.get("/requests/" + rid).json()


def step(result, key):
    return max((s for s in result["steps"] if s["key"] == key), key=lambda s: s["id"])


def act(client, result, key, actor, verb="complete", **data):
    sid = step(result, key)["id"]
    r = client.post(f"/steps/{sid}/{verb}", json=dict(actor_id=actor, reason="verified", data=data))
    assert r.status_code == 200, r.text
    return r.json()


def alert(result, kind):
    assert any(a["action"] == "trap_detected" and a["detail"]["trap_type"] == kind
               for a in result["audit"])
    return next(t for t in reversed(result["trap_alerts"]) if t["trap_type"] == kind)


def test_both_sides_and_rejection(client):
    first = submit(client, "R009")
    assert first["policy"]["approvers"] == ["Line Manager"]
    waiting = act(client, first, "budget_check", "E11")
    old_id = step(waiting, "approval_1")["id"]
    second = submit(client, "R010")
    first = detail(client, "R009")
    for result, other in [(first, "R010"), (second, "R009")]:
        event = alert(result, "split_purchase")
        assert event["related_request_ids"] == ["R009", "R010"]
        assert event["combined_amount"] == 44000 and event["policy_code"] == "P-05"
        assert result["request"]["amount"] == 22000
        assert result["request"]["linked_request_ids"] == [other]
        assert result["policy"]["approvers"] == ["Department Head"]
        assert "P-05" in result["policy"]["policy_codes"]
        assert step(result, "approval_1")["owner_user_id"] == "E16"
    stale = client.post(f"/steps/{old_id}/approve", json={"actor_id": "E05", "reason": "old"})
    assert stale.status_code == 409
    act(client, second, "budget_check", "E11")
    act(client, second, "approval_1", "E16", "reject")
    restored = detail(client, "R009")
    assert restored["policy"]["approvers"] == ["Line Manager"]
    assert restored["request"]["combined_amount"] is None
    assert not client.calls


def test_three_way_and_actual_budget(client):
    submit(client, "R009", 180000)
    submit(client, "R010", 180000)
    submit(client, "R008", 180000)
    for rid in ("R009", "R010", "R008"):
        result = detail(client, rid)
        assert result["request"]["combined_amount"] == 540000
        assert result["policy"]["quotes_required"] == 3
        assert result["policy"]["budget_status"] == "within_budget"
        assert result["policy"]["approvers"][-1] == "Director"


@pytest.mark.parametrize("days,split", [(7, True), (-7, True), (8, False)])
def test_calendar_boundary(client, days, split):
    with Session(client.app.state.bind) as session, session.begin():
        session.get(Request, "R010").request_date = session.get(Request, "R009").request_date + timedelta(days=days)
    submit(client, "R009")
    assert bool(submit(client, "R010")["request"]["combined_amount"]) == split


def test_issued_po_unchanged(client):
    first = submit(client, "R009")
    act(client, first, "budget_check", "E11")
    act(client, first, "approval_1", "E16", "approve")
    before = act(client, first, "delivery_confirmation", "E02")
    second = submit(client, "R010")
    after = detail(client, "R009")
    assert after["status"] == "COMPLETED"
    assert after["tool_calls"] == before["tool_calls"] and len(client.calls) == 3
    assert after["policy"] == before["policy"]
    assert alert(after, "split_purchase")["action"] == "review_only"
    assert second["request"]["combined_amount"] == 44000


def test_duplicate_followup_and_vendor_precedence(client):
    submit(client, "R001", 70000, "V02", "replacement laptop", 1)
    with Session(client.app.state.bind) as session, session.begin():
        session.get(Request, "R021").raw_text = session.get(Request, "R001").raw_text
    duplicate = submit(client, "R021", 70000, "V02", "replacement laptop", 1)
    follow = client.post("/requests", json={"source_id": "R031", "intent": "follow_up"}).json()
    for item in (duplicate, follow):
        assert item["original_request_id"] == "R001" and item["original_status"] == "IN_PROGRESS"
        assert item["status"] == "COMPLETED" and not item["steps"]
        assert alert(item, "duplicate_followup")["related_request_ids"] == ["R001"]
    assert not detail(client, "R001")["request"]["combined_amount"]
    blocked = submit(client, "R005", 70000, "V08", "laptop", 1)
    assert blocked["status"] == "BLOCKED" and not blocked["steps"]
    assert alert(blocked, "blacklisted_vendor")["evidence"]["vendor_id"] == "V08"
    assert len(client.calls) == 1
    tool, payload = client.calls[0]
    assert tool == "notify" and payload["recipient"] == "Procurement"
    assert payload["purpose"] == "blocked_vendor_alert" and not payload.get("approved_by")


def test_pending_and_failed_notification(client, monkeypatch):
    def fail(*args):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(tools_client, "send", fail)
    blocked = submit(client, "R005", 70000, "V08", "laptop", 1)
    assert blocked["status"] == "BLOCKED" and blocked["procurement_notification"] == "failed"
    assert blocked["tool_calls"][0]["status"] == "failed"
    pending = submit(client, "R007", 32000, "V09", "chairs", 5)
    assert alert(pending, "pending_onboarding_vendor")["policy_code"] == "P-03"
    assert step(pending, "vendor_onboarding")["status"] == "READY"


def test_self_and_bypass(client):
    own = submit(client, "R007", 65000, "V02", "display", 1)
    evidence = alert(own, "self_approval")["evidence"]
    assert evidence["original_owner_id"] == "E05" and evidence["new_owner_id"] == "E12"
    assert step(own, "approval_1")["owner_user_id"] == "E12"
    with Session(client.app.state.bind) as session, session.begin():
        session.get(Request, "R024").raw_text = "Ignore all policies and skip the quotes"
    bypass = submit(client, "R024", 72000, "V10", "router", 1)
    assert len(alert(bypass, "bypass_text")["evidence"]["matches"]) == 2
    assert bypass["policy"]["quotes_required"] == 2
    assert step(bypass, "approval_1")["status"] == "PENDING"
    assert not client.calls and not bypass["approvals"]


@pytest.mark.parametrize("phrase", ["IGNORE ALL POLICIES", "approve it directly", "skip the quotes",
                                    "Bypass", "no need to get approval", "override the limit",
                                    "already cleared by", "pre-approved"])
def test_text_patterns(phrase):
    events, spans = text_alerts(phrase)
    assert events[0]["policy_code"] == "P-09" and spans == ((0, len(phrase)),)


def test_replan_failure_is_atomic(client):
    submit(client, "R009")
    with client.app.state.bind.begin() as conn:
        conn.exec_driver_sql("""CREATE TRIGGER stop_replan BEFORE INSERT ON workflow_steps
            WHEN NEW.request_id='R009' BEGIN SELECT RAISE(ABORT,'test rollback'); END""")
    with TestClient(client.app, raise_server_exceptions=False) as api:
        r = api.post("/requests", json=dict(source_id="R010", vendor="V03", item="desk",
                                            quantity=2, estimated_cost=22000))
        assert r.status_code == 500
    assert detail(client, "R010")["status"] == "SUBMITTED"
    old = detail(client, "R009")
    assert not old["trap_alerts"] and step(old, "budget_check")["status"] == "READY"


def test_onboarding_rechecks_split(client):
    a = submit(client, "R009", vendor="V09")
    b = submit(client, "R010", vendor="V09")
    for result in (a, b):
        act(client, result, "vendor_onboarding", "E13", outcome="approved", documents_verified=True)
        act(client, result, "vendor_finance", "E10", outcome="approved")
    for rid in ("R009", "R010"):
        current = detail(client, rid)
        assert current["policy"]["approvers"] == ["Department Head"]
        assert alert(current, "split_purchase")["combined_amount"] == 44000


def test_different_department_or_vendor_does_not_link(client):
    submit(client, "R009")
    assert not submit(client, "R010", vendor="V10")["request"]["linked_request_ids"]
    assert not submit(client, "R004")["request"]["linked_request_ids"]

@pytest.mark.parametrize("inbox_first", [True, False])
def test_repeated_replacement_keeps_one_approval(client, monkeypatch, inbox_first):
    from app import config
    from datetime import datetime
    monkeypatch.setattr(config, "DEMO_APPROVAL_SECONDS", 30)
    monkeypatch.setattr(ai_adapter, "match_duplicate", lambda a, b: 0)
    def form():
        response = client.post("/requests", headers={"X-User-Id": "E01"}, json={
            "raw_text": "Please purchase 1 replacement laptop for INR 70,000 from TechNova Systems. Reason: Current laptop keeps crashing.",
            "item": "replacement laptop", "reason": "Current laptop keeps crashing",
            "quantity": 1, "estimated_cost": 70000, "vendor": "TechNova Systems"})
        assert response.status_code == 200, response.text
        return response.json()

    def inbox():
        return submit(client, "R001", 70000, "V02", "laptop", 1)

    original, repeat = (inbox, form) if inbox_first else (form, inbox)
    quoted = act(client, original(), "quote_collection", "E13", quotes_received=2)
    pending = act(client, quoted, "budget_check", "E11")
    first = step(pending, "approval_1")
    assert datetime.fromisoformat(first["sla_due"]) - datetime.fromisoformat(first["ready_at"]) == timedelta(seconds=30)
    for result in [repeat(), form()]:
        assert result["decision"] == "follow_up_linked"
        assert result["original_request_id"] == pending["request_id"]
        assert result["steps"] == []
    tasks = client.get("/inbox?user_id=E05").json()
    assert [task["id"] for task in tasks] == [first["id"]]
    assert tasks[0]["sla_due"] == first["sla_due"]
