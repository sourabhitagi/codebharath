"""Append-only, transaction-scoped events for the procurement lifecycle."""
from contextlib import contextmanager
from datetime import timezone

from fastapi import APIRouter, Request as HttpRequest
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import AuditLog, Request, User


@contextmanager
def transaction(session):
    """Acquire the SQLite write lock before reading the state to be changed."""
    with session.begin():
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield session


def write(session, request_id, actor, action, policy_code, detail):
    if actor != "system" and (not actor or session.get(User, actor) is None):
        raise AppError(403, "not_authorised", "Unknown audit actor")
    if not action or not policy_code or not isinstance(detail, dict):
        raise AppError(422, "validation_error", "Audit action, policy and evidence are required")
    entry = AuditLog(request_id=request_id, actor=actor, action=action,
                     policy_code=policy_code, detail=detail)
    session.add(entry)
    # Surface constraint or serialization failures inside the caller's transaction.
    session.flush()
    return entry


def history(session, request_id):
    if session.get(Request, request_id) is None:
        raise AppError(404, "not_found", "Request not found")
    return session.scalars(select(AuditLog).where(AuditLog.request_id == request_id)
                           .order_by(AuditLog.created_at, AuditLog.id)).all()


router = APIRouter(tags=["Audit"])


@router.get("/audit/{request_id}")
def read_audit(request_id: str, request: HttpRequest):
    with Session(request.app.state.bind) as session:
        return [
            dict(id=row.id, request_id=row.request_id, actor=row.actor,
                 action=row.action, policy_code=row.policy_code, detail=row.detail,
                 created_at=row.created_at.replace(tzinfo=timezone.utc))
            for row in history(session, request_id)
        ]