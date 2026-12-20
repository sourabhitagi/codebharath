from datetime import datetime, timedelta
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed
from app.errors import AppError
from app.main import create_app
from app.models import Approval, AuditLog, Request, WorkflowStep
from app.services import audit
from app.services.state_machine import transition, InvalidTransition

AT = datetime(2026, 11, 12, 4, 30)


@pytest.fixture
def engine(tmp_path):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "states.db"))
    seed.seed(bind)
    yield bind
    bind.dispose()


def move(session, row, target, actor="system", reason="test evidence", at=AT):
    return transition(row, target, actor=actor, reason=reason, at=at, session=session)


def add_step(session, key, number, kind, owner, deps=(), request_id="R001"):
    step = WorkflowStep(request_id=request_id, sequence=number, key=key, name=key,
                        kind=kind, owner_user_id=owner, original_owner_id=owner,
                        owner_role="Department Head" if kind == "approval" else "Procurement",
                        policy_code="P-01" if kind == "approval" else "P-02",
                        depends_on=list(deps))
    session.add(step)
    session.flush()
    return step


def plan(session):
    req = session.get(Request, "R001")
    req.intent = "purchase"
    req.policy_result_json = {"quotes_required": 2}
    req.quotes_received = 2
    for state in ("PARSED", "POLICY_CHECKED", "IN_PROGRESS"):
        move(session, req, state)
    collect = add_step(session, "quote_collection", 1, "task", "E13")
    approval = add_step(session, "approval_1", 2, "approval", "E05", [collect.id])
    return req, collect, approval


def waiting(session):
    req, collect, approval = plan(session)
    move(session, collect, "READY")
    move(session, collect, "COMPLETED", "E13")
    move(session, approval, "READY")
    move(session, approval, "WAITING_APPROVAL")
    return req, approval


def test_sequential_approvals_and_audit_api(engine):
    with Session(engine) as session, audit.transaction(session):
        req, first = waiting(session)
        second = add_step(session, "approval_2", 3, "approval", "E11", [first.id])
        second.owner_role = "Finance Head"
        assert req.status == "WAITING_APPROVAL"
        move(session, first, "COMPLETED", "E05")
        assert req.status == "IN_PROGRESS"
        move(session, second, "READY")
        move(session, second, "WAITING_APPROVAL")
        move(session, second, "COMPLETED", "E11")
        assert req.status == "APPROVED"
        assert session.scalar(select(func.count()).select_from(Approval)) == 2
        move(session, req, "EXECUTING")
        close = add_step(session, "close", 4, "system", None, [second.id])
        move(session, close, "READY")
        move(session, close, "COMPLETED")
        assert req.status == "COMPLETED"
        with pytest.raises(InvalidTransition):
            move(session, req, "IN_PROGRESS")
    with TestClient(create_app(engine)) as client:
        rows = client.get("/audit/R001").json()
        assert [r["id"] for r in rows] == sorted(r["id"] for r in rows)
        assert all(r["policy_code"] and r["detail"]["reason"] for r in rows)
        assert rows[-1]["detail"]["to"] == "COMPLETED"
        assert any(r["actor"] == "E11" and r["detail"]["to"] == "APPROVED" for r in rows)
        assert client.get("/audit/R002").json() == []
        result = client.get("/audit/unknown")
        assert result.status_code == 404 and result.json()["error"] == "not_found"
        assert client.post("/audit/R001", json={}).status_code == 405


def test_dependency_guards(engine):
    with Session(engine) as session, audit.transaction(session):
        req, collect, approval = plan(session)
        with pytest.raises(InvalidTransition) as error:
            move(session, approval, "READY")
        assert error.value.status == 409
        assert error.value.payload["detail"] == {"from": "PENDING", "to": "READY"}
        with pytest.raises(InvalidTransition):
            move(session, req, "WAITING_APPROVAL")
        foreign = add_step(session, "other", 1, "task", "E13", request_id="R002")
        foreign.status = "COMPLETED"
        collect.depends_on = [foreign.id]
        with pytest.raises(InvalidTransition):
            move(session, collect, "READY")
        assert len(audit.history(session, req.id)) == 3


@pytest.mark.parametrize("actor", ["E01", "E09", "system", "unknown"])
def test_wrong_actor(engine, actor):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        if actor == "E01":
            approval.owner_user_id = actor
        with pytest.raises(AppError) as error:
            move(session, approval, "COMPLETED", actor)
        assert error.value.status == 403
        assert req.status == "WAITING_APPROVAL"
        assert not session.scalar(select(Approval))


def test_missing_reason_and_quotes(engine):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        req.quotes_received = 1
        for target, reason in [("REJECTED", " "), ("COMPLETED", "looks fine")]:
            with pytest.raises(AppError) as err:
                move(session, approval, target, "E05", reason)
            assert err.value.status == 422
        assert not session.scalar(select(Approval))
        move(session, approval, "REJECTED", "E05", "Wrong spec")
        assert req.status == "REJECTED"
        assert session.scalar(select(Approval)).decision == "rejected"


def test_changes_preserve_steps(engine):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        move(session, req, "CHANGES_REQUESTED", "E05", "Need more details")
        assert approval.status == "WAITING_APPROVAL"
        with pytest.raises(InvalidTransition):
            move(session, approval, "COMPLETED", "E05")
        with pytest.raises(InvalidTransition):
            move(session, req, "IN_PROGRESS")
        move(session, approval, "SUPERSEDED")
        move(session, req, "IN_PROGRESS")
        assert session.scalar(select(Approval)).decision == "changes_requested"
        assert approval.status == "SUPERSEDED"


def test_escalation_requires_deadline_and_reroute(engine):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        approval.sla_due = AT
        with pytest.raises(InvalidTransition):
            move(session, approval, "ESCALATED")
        move(session, approval, "ESCALATED", at=AT + timedelta(seconds=1))
        with pytest.raises(InvalidTransition):
            move(session, approval, "WAITING_APPROVAL")
        approval.owner_user_id = "E09"
        with pytest.raises(AppError) as error:
            move(session, approval, "WAITING_APPROVAL")
        assert error.value.status == 403
        approval.owner_user_id = "E16"
        move(session, approval, "WAITING_APPROVAL", at=AT + timedelta(seconds=2))
        assert req.status == "WAITING_APPROVAL"
        assert not session.scalar(select(Approval))
        assert audit.history(session, req.id)[-1].detail["previous_owner_id"] == "E05"
        with pytest.raises(AppError):
            move(session, approval, "COMPLETED", "E16", at=datetime(2027, 1, 1))
        move(session, approval, "COMPLETED", "E16")
        assert req.status == "APPROVED"


def test_non_purchase_and_blocked_guards(engine):
    with Session(engine) as session, audit.transaction(session):
        req = session.get(Request, "R014")
        move(session, req, "PARSED")
        with pytest.raises(InvalidTransition):
            move(session, req, "COMPLETED")
        req.intent = "policy_question"
        move(session, req, "COMPLETED")
        blocked = session.get(Request, "R005")
        move(session, blocked, "PARSED")
        move(session, blocked, "BLOCKED", reason="blacklisted")
        with pytest.raises(InvalidTransition):
            move(session, blocked, "EXECUTING")


def test_retry_and_replay(engine):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        move(session, approval, "COMPLETED", "E05")
        with pytest.raises(InvalidTransition):
            move(session, approval, "COMPLETED", "E05")
        assert session.scalar(select(func.count()).select_from(Approval)) == 1
        move(session, req, "EXECUTING")
        move(session, req, "BLOCKED", reason="tool_failure")
        move(session, req, "EXECUTING")
        assert req.block_reason is None


def test_audit_failure_rolls_back_whole_decision(engine):
    with Session(engine) as session, audit.transaction(session):
        req, step = waiting(session)
        step_id = step.id
        count = len(audit.history(session, req.id))
        session.connection().exec_driver_sql("""
            CREATE TRIGGER fail_last_event BEFORE INSERT ON audit_log
            WHEN NEW.action='request_transition'
            BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END
        """)
    with pytest.raises(IntegrityError, match="audit unavailable"):
        with Session(engine) as session, audit.transaction(session):
            move(session, session.get(WorkflowStep, step_id), "COMPLETED", "E05")
    with Session(engine) as session:
        assert session.get(Request, "R001").status == "WAITING_APPROVAL"
        assert session.get(WorkflowStep, step_id).status == "WAITING_APPROVAL"
        assert session.scalar(select(Approval)) is None
        assert len(audit.history(session, "R001")) == count


def test_append_only_and_stale_sessions(engine):
    with Session(engine, expire_on_commit=False) as stale:
        old = stale.get(Request, "R001")
        stale.commit()
        with Session(engine) as session, audit.transaction(session):
            move(session, session.get(Request, "R001"), "PARSED")
        with pytest.raises(InvalidTransition):
            with audit.transaction(stale):
                move(stale, old, "PARSED")
    with engine.begin() as conn:
        for sql in ("UPDATE audit_log SET actor='E05'", "DELETE FROM audit_log",
                    "INSERT OR REPLACE INTO audit_log SELECT * FROM audit_log"):
            with pytest.raises(IntegrityError, match="append-only"):
                conn.exec_driver_sql(sql)


def test_pending_vendor_and_security_hold(engine):
    with Session(engine) as session, audit.transaction(session):
        req = session.get(Request, "R007")
        move(session, req, "PARSED")
        move(session, req, "POLICY_CHECKED")
        move(session, req, "BLOCKED", reason="vendor_pending")
        onboard = add_step(session, "vendor_onboarding", 1, "task", "E13", request_id=req.id)
        move(session, onboard, "READY")
        move(session, onboard, "COMPLETED", "E13")
        assert req.status == "IN_PROGRESS" and req.block_reason is None
        review = add_step(session, "security_review", 2, "task", "E08", [onboard.id], req.id)
        move(session, review, "READY")
        move(session, review, "BLOCKED", "E08", "security_review_failed")
        assert req.status == "BLOCKED" and req.block_reason == "security_review_failed"
        with pytest.raises(InvalidTransition):
            move(session, req, "EXECUTING")


def test_delegation_uses_india_calendar(engine):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        approval.owner_user_id = "E16"
        # Nov 20 at 19:00 UTC is Nov 21 in India. The grant has expired.
        with pytest.raises(AppError) as err:
            move(session, approval, "COMPLETED", "E16", at=datetime(2026, 11, 20, 19))
        assert err.value.status == 403
        assert req.status == "WAITING_APPROVAL"


def test_request_block_cannot_forge_retry(engine):
    with Session(engine) as session, audit.transaction(session):
        req, approval = waiting(session)
        with pytest.raises(InvalidTransition):
            move(session, req, "BLOCKED", reason="tool_failure")
        assert req.status == "WAITING_APPROVAL"