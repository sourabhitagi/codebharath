"""Exercise the read-only HTTP contract against a temporary seeded SQLite database."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed, tools_client
from app.main import create_app
from app.services import policy_engine, reference_data

URL = "/sandbox/evaluate"
BASE = dict(amount=620000, vendor="TechNova Systems", quote_count=2,
            department="Engineering", approver_on_leave=False)


@pytest.fixture
def client(tmp_path, monkeypatch):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "sandbox.db"))
    seed.seed(bind)
    calls = []

    def forbidden(*args, **kwargs):
        calls.append(args)
        pytest.fail("Sandbox attempted a tool call")

    monkeypatch.setattr(tools_client, "send", forbidden)
    with TestClient(create_app(bind), raise_server_exceptions=False) as api:
        yield api
    bind.dispose()
    assert calls == []


def preview(client, **changes):
    response = client.post(URL, json={**BASE, **changes})
    assert response.status_code == 200, response.text
    return response.json()


def snapshot(bind):
    with bind.connect() as conn:
        return {name: conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY rowid').all()
                for name in inspect(conn).get_table_names()}


def test_twenty_previews_leave_all_rows_unchanged(client):
    bind = client.app.state.bind
    before = snapshot(bind)
    assert len(before) == 14
    statements = []

    def trace(conn, cursor, statement, *args):
        statements.append(statement.strip().split()[0].upper())

    event.listen(bind, "before_cursor_execute", trace)
    try:
        for i in range(20):
            preview(client, amount=(24000, 70000, 210000, 620000)[i % 4],
                    vendor=("V02", "V08", "V04", "V09", "V03")[i % 5],
                    quote_count=i % 4, department=("Engineering", "Operations")[i % 2],
                    approver_on_leave=i >= 10)
    finally:
        event.remove(bind, "before_cursor_execute", trace)
    assert "SELECT" in statements and set(statements) <= {"PRAGMA", "BEGIN", "SELECT"}
    after = snapshot(bind)
    assert {k: len(v) for k, v in before.items()} == {k: len(v) for k, v in after.items()}
    assert before == after


def test_demo_and_engine_parity(client):
    with Session(client.app.state.bind) as session:
        ref = reference_data.load(session)
    for amount, roles, quotes in [
        (24000, ["Line Manager"], 0),
        (70000, ["Department Head"], 2),
        (210000, ["Department Head", "Finance Head"], 3),
        (620000, ["Department Head", "Finance Head", "Director"], 3),
    ]:
        result = preview(client, amount=amount)
        inp = policy_engine.PolicyInput(**{**BASE, "amount": amount})
        assert result == policy_engine.evaluate_policy(inp, ref).model_dump(mode="json")
        assert result["approvers"] == roles and result["quotes_required"] == quotes
    assert result["budget_status"] == "exception_required" and result["quotes_missing"] == 1
    assert result["expected_wait"] == "Finance median 61.8h"
    assert {"P-01", "P-02", "P-04"}.issubset(result["policy_codes"])
    assert preview(client, vendor="V02", department="D01") == result
    assert preview(client, vendor="  technova SYSTEMS ", department="engineering") == result


def test_every_control_and_current_balance(client):
    assert preview(client, vendor="V08")["decision"] == "blocked"
    assert preview(client, vendor="V09")["decision"] == "paused"
    assert preview(client, vendor="V04")["security_review_required"]
    assert preview(client, department="IT", amount=500000)["budget_status"] == "within_budget"
    assert preview(client, quote_count=3)["quotes_missing"] == 0
    assert preview(client, approver_on_leave=True)["delegate"] == "Shweta Pawar"
    assert preview(client, amount=70000)["budget_status"] == "within_budget"
    with client.app.state.bind.begin() as conn:
        assert conn.exec_driver_sql("PRAGMA query_only").scalar_one() == 0
        conn.execute(text("UPDATE departments SET budget_remaining=60000 WHERE id='D01'"))
    assert preview(client, amount=70000)["budget_status"] == "exception_required"


@pytest.mark.parametrize("bad", [
    {"vendor": "missing", "department": "missing"}, {"vendor": "v01"},
    {"department": "d01"}, {"vendor": "  "}, {"amount": 0}, {"amount": -50},
    {"amount": 0.25}, {"amount": True}, {"quote_count": -1}, {"quote_count": True},
    {"approver_on_leave": "false"}, {"requester_id": "E01"}, {"status": "APPROVED"},
])
def test_invalid_controls(client, bad):
    response = client.post(URL, json={**BASE, **bad})
    assert response.status_code == 422
    data = response.json()
    assert data["error"] == "validation_error" and data["message"]
    assert {f["field"][-1] for f in data["detail"]["fields"]} == set(bad)


def test_database_rejects_attempted_writes_and_recovers(client, monkeypatch):
    bind = client.app.state.bind
    before = snapshot(bind)
    attempts = []

    def try_write(session):
        assert session.execute(text("PRAGMA query_only")).scalar_one() == 1
        try:
            session.execute(text("UPDATE departments SET budget_remaining=0"))
        except OperationalError as exc:
            attempts.append(str(exc).lower())
            raise

    with monkeypatch.context() as patch:
        patch.setattr(reference_data, "load", try_write)
        assert client.post(URL, json=BASE).status_code == 500
    assert len(attempts) == 1 and "readonly" in attempts[0]
    assert before == snapshot(bind)
    with bind.begin() as conn:
        assert conn.exec_driver_sql("PRAGMA query_only").scalar_one() == 0
        conn.exec_driver_sql("UPDATE departments SET budget_remaining=budget_remaining")
    assert preview(client)["vendor_status"] == "approved"


def test_parallel_scenarios(client):
    before = snapshot(client.app.state.bind)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda n: preview(client, quote_count=n), range(4)))
    assert [r["quotes_missing"] for r in results] == [3, 2, 1, 0]
    assert before == snapshot(client.app.state.bind)