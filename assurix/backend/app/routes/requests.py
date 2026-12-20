"""Request intake, plan details, and human inbox queries."""
from fastapi import APIRouter, Header, Request as HttpRequest
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import Approval, Request, ToolCall, TrapAlert, WorkflowStep, now
from ..schemas import ConfirmBody, ParseBody
from ..services import allocation, audit, workflow_engine as workflow

router = APIRouter(tags=["Requests"])


def _step(step):
    data = {column.name: getattr(step, column.name) for column in WorkflowStep.__table__.columns}
    end = step.completed_at or now()
    data["waiting_hours"] = max(0, (end - step.ready_at).total_seconds() / 3600) if step.ready_at else 0
    return data


def _detail(session, row):
    steps = session.scalars(select(WorkflowStep).where(WorkflowStep.request_id == row.id)
                            .order_by(WorkflowStep.sequence, WorkflowStep.id)).all()
    return {
        "request": row, "request_id": row.id, "status": row.status, "policy": row.policy_result_json,
        "steps": [_step(s) for s in steps],
        "trap_alerts": session.scalars(select(TrapAlert).where(TrapAlert.request_id == row.id)
                                       .order_by(TrapAlert.id)).all(),
        "audit": audit.history(session, row.id),
        "tool_calls": session.scalars(select(ToolCall).where(ToolCall.request_id == row.id)
                                      .order_by(ToolCall.id)).all(),
        "allocation": allocation.status(session, row.department, row.item),
        "approvals": session.scalars(select(Approval).join(WorkflowStep)
                                     .where(WorkflowStep.request_id == row.id)
                                     .order_by(Approval.id)).all(),
    }


@router.post("/requests/parse")
def parse(body: ParseBody, request: HttpRequest, x_user_id: str | None = Header(None)):
    with Session(request.app.state.bind) as session, audit.transaction(session):
        return workflow.parse(session, body, x_user_id)


@router.post("/requests")
def confirm(body: ConfirmBody, request: HttpRequest, x_user_id: str | None = Header(None)):
    with Session(request.app.state.bind, expire_on_commit=False) as session:
        with audit.transaction(session):
            row, result = workflow.confirm(session, body, x_user_id)
            if not isinstance(result, AppError):
                return {**result, **_detail(session, row)}
        raise result


@router.get("/requests")
def list_requests(request: HttpRequest, status: str | None = None,
                  requester_id: str | None = None, intent: str | None = None):
    query = select(Request).order_by(Request.id)
    for column, value in [(Request.status, status), (Request.requester_id, requester_id),
                          (Request.intent, intent)]:
        if value is not None:
            query = query.where(column == value)
    with Session(request.app.state.bind) as session:
        return session.scalars(query).all()


@router.get("/requests/{request_id}")
def detail(request_id: str, request: HttpRequest):
    with Session(request.app.state.bind) as session:
        return _detail(session, workflow.get_request(session, request_id))


@router.get("/inbox")
def inbox(request: HttpRequest, user_id: str | None = None, role: str | None = None):
    query = select(WorkflowStep).join(Request).where(
        WorkflowStep.status.in_(["READY", "IN_PROGRESS", "WAITING_APPROVAL", "ESCALATED"]),
        WorkflowStep.kind != "system", Request.status.notin_(["REJECTED", "CHANGES_REQUESTED", "COMPLETED"])
    ).order_by(WorkflowStep.ready_at, WorkflowStep.id)
    if user_id:
        query = query.where(WorkflowStep.owner_user_id == user_id)
    if role:
        from sqlalchemy import func
        key = role.strip().replace("_", " ").casefold()
        query = query.where(func.lower(WorkflowStep.owner_role) == ("finance head" if key == "finance" else key))
    with Session(request.app.state.bind) as session:
        return [_step(step) for step in session.scalars(query)]

@router.get("/allocation")
def allocation_status(request: HttpRequest, department: str, item: str):
    with Session(request.app.state.bind) as session:
        return allocation.status(session, department, item) or {
            "department": department, "item": item, "limit": None,
            "reserved": 0, "remaining": None, "period": allocation.PERIOD}
