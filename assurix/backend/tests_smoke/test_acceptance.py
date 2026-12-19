"""Final contract checks on disposable backend databases."""
import sys
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session
from sqlalchemy import inspect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed
from app.main import create_app
from app.models import User

READ = {"/health", "/users", "/departments", "/vendors", "/policies", "/requests",
        "/requests/{request_id}", "/inbox", "/audit/{request_id}", "/analytics/bottlenecks"}
WRITE = {"/requests/parse", "/requests", "/steps/{step_id}/complete", "/steps/{step_id}/approve",
         "/steps/{step_id}/reject", "/steps/{step_id}/requestchanges", "/sandbox/evaluate",
         "/requests/{request_id}/resubmit", "/requests/{request_id}/retry-execution",
         "/system/escalation-scan"}


@pytest.fixture
def engine(tmp_path):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "contract.db"))
    seed.seed(bind)
    yield bind
    bind.dispose()


def test_documented_routes_and_lists(engine):
    with TestClient(create_app(engine)) as client:
        paths = client.get("/openapi.json").json()["paths"]
        assert all("get" in paths[p] for p in READ)
        assert all("post" in paths[p] for p in WRITE)
        assert client.get("/docs").status_code == 200
        for path, count in [("users", 18), ("departments", 7), ("vendors", 10), ("policies", 10)]:
            result = client.get("/" + path)
            assert result.status_code == 200
            rows = result.json()
            assert len(rows) == count
            ids = [r["code" if path == "policies" else "id"] for r in rows]
            assert ids == sorted(set(ids))
        assert client.get("/policies").json()[0]["structured_rule"]["parameters"]["approval_bands"]
        assert client.get("/departments").json()[0]["budget_remaining"] == 380000


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_frontend_cors(engine, origin):
    with TestClient(create_app(engine)) as client:
        for path in WRITE:
            r = client.options(path, headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                             "Access-Control-Request-Headers": "content-type,x-user-id"})
            assert r.status_code == 200 and r.headers["access-control-allow-origin"] == origin
        assert "access-control-allow-origin" not in client.get("/health", headers={"Origin": "https://invalid.test"}).headers


def test_manager_review_on_missing_delegate(engine):
    with Session(engine) as session, session.begin():
        session.get(User, "E10").delegate_id = None
    with TestClient(create_app(engine)) as client:
        response = client.post("/requests", json={"source_id": "R004", "vendor": "V06", "quantity": 1,
                                                   "estimated_cost": 25001, "item": "workbench"})
        result = response.json()
        assert result["policy"]["flag_for_human"] is True
        step = next(s for s in result["steps"] if s["key"] == "approval_1")
        assert step["original_owner_id"] == "E10" and step["owner_user_id"] == "E05"
        assert any(e["policy_code"] == "P-07" for e in result["audit"])
        assert not result["approvals"] and not result["tool_calls"]


def test_reset_and_seed_preserve_schema(engine):
    with TestClient(create_app(engine)) as client:
        assert client.post("/requests/parse", json={"source_id": "R001"}).is_success
    seed.seed(engine)
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT status FROM requests WHERE id='R001'").scalar() == "PARSED"
    assert seed.reset(engine) == seed.seed(engine)
    with engine.connect() as conn:
        assert len(inspect(conn).get_table_names()) == 14
        assert conn.exec_driver_sql("SELECT COUNT(*) FROM requests WHERE status='SUBMITTED'").scalar() == 31
        assert not conn.exec_driver_sql("PRAGMA foreign_key_check").all()
        assert conn.exec_driver_sql("SELECT count(*) FROM audit_log").scalar() == 0
        assert conn.exec_driver_sql("SELECT count(*) FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_log'").scalar() == 3