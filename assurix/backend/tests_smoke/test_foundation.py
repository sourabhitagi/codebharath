import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import initialize, make_engine
from app.main import create_app


@pytest.fixture
def engine(tmp_path):
    bind = make_engine("sqlite:///" + str(tmp_path / "test.db"))
    initialize(bind)
    yield bind
    bind.dispose()


def test_schema(engine):
    initialize(engine)
    assert set(inspect(engine).get_table_names()) == {
        "users", "departments", "vendors", "policies", "requests", "workflow_steps",
        "approvals", "trap_alerts", "audit_log", "tool_calls", "past_cases",
        "historical_cases", "budgets", "delegations",
    }
    with engine.connect() as conn:
        for key, expected in [("busy_timeout", 5000), ("foreign_keys", 1), ("journal_mode", "wal")]:
            assert conn.exec_driver_sql("PRAGMA " + key).scalar() == expected


def test_health(engine):
    with TestClient(create_app(engine)) as client:
        origin = "http://localhost:5173"
        result = client.get("/health", headers={"Origin": origin})
        assert result.json()["database"] == "connected"
        assert result.headers["access-control-allow-origin"] == origin
        assert client.get("/docs").status_code == 200
        assert client.get("/absent").json()["error"] == "not_found"


def test_constraints(engine):
    with engine.begin() as conn:
        sql = conn.exec_driver_sql
        sql("INSERT INTO users(id,name,role) VALUES ('U','Test','Employee')")
        sql("""INSERT INTO requests(id,requester_id,department,raw_text,request_date,
            quotes_received,status,created_at,updated_at)
            VALUES ('T','U','Test','Test',CURRENT_DATE,0,'SUBMITTED',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)""")
        sql("""INSERT INTO audit_log(request_id,actor,action,created_at)
            VALUES ('T','system','test',CURRENT_TIMESTAMP)""")
        for stmt in ["UPDATE audit_log SET actor='U'", "DELETE FROM audit_log"]:
            with pytest.raises(IntegrityError, match="append-only"):
                sql(stmt)
        insert = "INSERT INTO tool_calls(request_id,tool,status,created_at) VALUES ('T','po',?,CURRENT_TIMESTAMP)"
        for status in ["failed", "failed", "success"]:
            sql(insert, (status,))
        with pytest.raises(IntegrityError):
            sql(insert, ("success",))