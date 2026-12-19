from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed, tools_client
from app.main import create_app
from app.models import Department, Vendor

REAL_SEND = tools_client.send


@pytest.fixture
def client(tmp_path, monkeypatch):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "actions.db"))
    seed.seed(bind)
    calls = []
    failures = {}

    def send(tool, payload):
        calls.append((tool, payload.copy()))
        if failures.get(tool):
            raise failures.pop(tool)
        return dict(ok=True, simulated=True, tool=tool, request_id=payload["request_id"],
                    idempotency_key=payload["idempotency_key"], message_id="MSG", po_id="PO")

    monkeypatch.setattr(tools_client, "send", send)
    with TestClient(create_app(bind)) as api:
        api.calls, api.failures = calls, failures
        yield api
    bind.dispose()


def start(c, rid="R001", amount=70000, vendor="V01", item="laptop"):
    r = c.post("/requests", json=dict(source_id=rid, quantity=1, estimated_cost=amount,
                                      vendor=vendor, item=item))
    assert r.status_code == 200, r.text
    return {s["key"]: s["id"] for s in r.json()["steps"]}


def act(c, sid, actor, action="complete", reason="Checked", code=200, **data):
    r = c.post(f"/steps/{sid}/{action}", json=dict(actor_id=actor, reason=reason, data=data))
    assert r.status_code == code, r.text
    return r.json()


def waiting(c):
    s = start(c)
    act(c, s["quote_collection"], "E06", quotes_received=2)
    result = act(c, s["budget_check"], "E04", exception=True)
    assert result["status"] == "WAITING_APPROVAL"
    assert not result["steps"][1]["data"]["exception"] and not c.calls
    return s


def test_end_to_end(client):
    s = waiting(client)
    result = act(client, s["approval_1"], "E02", "approve")
    assert result["status"] == "EXECUTING"
    assert [t for t, _ in client.calls] == ["notify", "email", "po"]
    assert client.calls[-1][1]["approved_by"] == ["E02"]
    assert client.calls[-1][1]["idempotency_key"] == "PO-R001"
    assert result["steps"][3]["data"]["approved_by"]["name"] == "Ms Fernandes"
    assert act(client, s["approval_1"], "E02", "approve")["idempotent_replay"]
    final = act(client, s["delivery_confirmation"], "E01")
    assert final["status"] == "COMPLETED" and len(final["approvals"]) == 1
    assert all(step["status"] == "COMPLETED" for step in final["steps"])
    assert client.post("/requests/R001/retry-execution").json()["idempotent_replay"]
    assert len(client.calls) == 3


def test_unauthorized_and_partial(client):
    s = start(client)
    act(client, s["approval_1"], "E02", "approve", code=409)
    act(client, s["po_execution"], "system", code=403)
    act(client, s["quote_collection"], "E09", quotes_received=2, code=403)
    act(client, s["quote_collection"], "E06", quotes_received=True, code=422)
    result = act(client, s["quote_collection"], "E06", quotes_received=1, code=422)
    assert result["error"] == "quotes_insufficient"
    state = client.get("/requests/R001").json()
    assert state["request"]["quotes_received"] == 1 and state["steps"][0]["status"] == "IN_PROGRESS"
    act(client, s["quote_collection"], "E06", quotes_received=1)
    act(client, s["budget_check"], "E04")
    for user in ("E01", "E09", "unknown", "system"):
        act(client, s["approval_1"], user, "approve", code=403)
    for action in ("approve", "reject", "requestchanges"):
        act(client, s["approval_1"], "E02", action, reason=" ", code=422)
    assert act(client, s["approval_1"], "E02", "reject")["status"] == "REJECTED"
    act(client, s["approval_1"], "E02", "approve", code=409)
    assert not client.calls


def test_http_500_retry_and_receipt_integrity(client, monkeypatch):
    import json
    sent = []

    def respond(request):
        payload = json.loads(request.content)
        tool = request.url.path.strip("/")
        sent.append((tool, payload["idempotency_key"]))
        if tool == "po" and len(sent) == 3:
            return httpx.Response(500, json={"detail": "temporary error"})
        return httpx.Response(200, json={"ok": True, "simulated": True, "tool": tool,
            "request_id": payload["request_id"], "idempotency_key": payload["idempotency_key"],
            "po_id": "PO-TEST", "message_id": "MSG-TEST"})

    # Exercise the real HTTP payload and receipt checks, with no network connection.
    def post(url, json, timeout, trust_env):
        with httpx.Client(transport=httpx.MockTransport(respond)) as api:
            return api.post(url, json=json)

    s = waiting(client)
    monkeypatch.setattr(tools_client, "send", REAL_SEND)
    monkeypatch.setattr(tools_client.httpx, "post", post)
    act(client, s["approval_1"], "E02", "approve", code=502)
    result = client.post("/requests/R001/retry-execution").json()
    assert result["status"] == "EXECUTING"
    assert sent == [("notify", "NOTIFY-R001"), ("email", "EMAIL-R001"),
                    ("po", "PO-R001"), ("po", "PO-R001")]
    assert [t["status"] for t in result["tool_calls"]] == ["success", "success", "failed", "success"]


def test_multiple_ordinary_approvals(client):
    s = start(client, "R021", 100001, "V01", "workstation")
    act(client, s["quote_collection"], "E06", quotes_received=2)
    act(client, s["budget_check"], "E04")
    act(client, s["approval_2"], "E04", "approve", code=409)
    first = act(client, s["approval_1"], "E02", "approve")
    assert first["status"] == "WAITING_APPROVAL" and not client.calls
    act(client, s["approval_2"], "E04", "approve")
    assert client.calls[-1][1]["approved_by"] == ["E02", "E04"]


def test_concurrent_decisions(client):
    s = waiting(client)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: act(client, s["approval_1"], "E02", "approve"), range(2)))
    assert sorted(r["idempotent_replay"] for r in results) == [False, True]
    assert len(client.calls) == 3
    assert len(client.get("/requests/R001").json()["approvals"]) == 1


@pytest.mark.parametrize("failure", ["notify", "email", "po"])
def test_tool_failure(client, failure):
    s = waiting(client)
    client.failures[failure] = httpx.ReadTimeout("test")
    error = act(client, s["approval_1"], "E02", "approve", code=502)
    assert error["error"] == "tool_failure"
    result = client.get("/requests/R001").json()
    assert result["status"] == "BLOCKED" and result["request"]["block_reason"] == "tool_failure"
    assert result["steps"][3]["status"] == "BLOCKED"
    assert result["tool_calls"][-1]["status"] == "failed"
    assert not any(t["tool"] == "po" and t["status"] == "success" for t in result["tool_calls"])
    assert client.post("/requests/R001/retry-execution").json()["status"] == "EXECUTING"
    assert client.post("/requests/R001/retry-execution").json()["idempotent_replay"]
    order = ["notify", "email", "po"]
    order.insert(order.index(failure), failure)
    assert [t for t, _ in client.calls] == order
    with Session(client.app.state.bind) as session:
        assert session.get(Department, "D01").budget_remaining == 310000


def test_resubmit(client):
    s = waiting(client)
    res = act(client, s["approval_1"], "E02", "requestchanges")
    assert res["status"] == "CHANGES_REQUESTED"
    body = dict(source_id="R001", quantity=1, vendor="V01", item="monitor", estimated_cost=24000)
    url = "/requests/R001/resubmit"
    assert client.post(url, json=body, headers={"X-User-Id": "E09"}).status_code == 403
    result = client.post(url, json=body, headers={"X-User-Id": "E01"}).json()
    assert result["request"]["quotes_received"] == 0 and result["status"] == "IN_PROGRESS"
    assert any(t["status"] == "SUPERSEDED" for t in result["steps"])
    current = {t["key"]: t["id"] for t in result["steps"] if t["id"] > max(s.values())}
    act(client, current["budget_check"], "E04")
    act(client, current["approval_1"], "E03", "approve")
    assert client.calls[-1][1]["approved_by"] == ["E03"] and client.calls[-1][1]["amount"] == 24000


def test_dynamic_budget(client):
    s = start(client)
    act(client, s["quote_collection"], "E06", quotes_received=2)
    with Session(client.app.state.bind) as session, session.begin():
        session.get(Department, "D01").budget_remaining = 100
    result = act(client, s["budget_check"], "E04", exception=False)
    extra = next(t for t in result["steps"] if t["key"] == "budget_exception_approval")
    assert extra["status"] == "WAITING_APPROVAL"
    act(client, extra["id"], "E04", "approve")
    assert not client.calls
    act(client, s["approval_1"], "E02", "approve")
    assert client.calls[-1][1]["approved_by"] == ["E04", "E02"]


@pytest.mark.parametrize("outcome", ["pass", "fail"])
def test_security(client, outcome):
    s = start(client, "R011", 90000, "V04", "software")
    act(client, s["quote_collection"], "E06", quotes_received=2)
    act(client, s["budget_check"], "E04")
    result = act(client, s["security_review"], "E07", outcome=outcome)
    assert result["status"] == ("BLOCKED" if outcome == "fail" else "WAITING_APPROVAL")
    assert not client.calls


@pytest.mark.parametrize("outcome", ["approved", "rejected"])
def test_onboarding(client, outcome):
    s = start(client, "R007", 32000, "V05", "chairs")
    result = act(client, s["vendor_onboarding"], "E06", outcome=outcome)
    assert result["status"] == ("REJECTED" if outcome == "rejected" else "IN_PROGRESS")
    if outcome == "approved":
        assert result["policy"]["vendor_status"] == "approved"
    assert not client.calls


def test_vendor_rechecked(client):
    s = waiting(client)
    with Session(client.app.state.bind) as session, session.begin():
        session.get(Vendor, "V01").status = "blacklisted"
    act(client, s["approval_1"], "E02", "approve", code=409)
    assert not client.calls