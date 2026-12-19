from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from ..errors import AppError
from ..schemas import ConfirmBody
from ..services import approvals, audit, execution, workflow_engine
from .requests import _detail

router = APIRouter(tags=["Step actions"])


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    actor_id: str = Field(min_length=1)
    reason: str | None = Field(None, max_length=2000)
    data: dict = Field(default_factory=dict)


def _response(bind, rid, replay):
    with Session(bind) as session:
        row = workflow_engine.get_request(session, rid)
        return {**_detail(session, row), "idempotent_replay": replay}


def _action(request, step_id, action, body):
    bind = request.app.state.bind
    with Session(bind) as session, audit.transaction(session):
        rid, replay, error = approvals.act(session, step_id, action, body)
        execute = action == "approve" and workflow_engine.get_request(session, rid).status == "APPROVED"
    if error:
        raise error
    # Commit the human decision before making any HTTP request.
    if execute:
        execution.run(rid, bind=bind)
    return _response(bind, rid, replay)


@router.post("/steps/{step_id}/complete")
def complete(request: Request, step_id: int, body: Action):
    return _action(request, step_id, "complete", body)


@router.post("/steps/{step_id}/approve")
def approve(request: Request, step_id: int, body: Action):
    return _action(request, step_id, "approve", body)


@router.post("/steps/{step_id}/reject")
def reject(request: Request, step_id: int, body: Action):
    return _action(request, step_id, "reject", body)


@router.post("/steps/{step_id}/requestchanges")
def request_changes(request: Request, step_id: int, body: Action):
    return _action(request, step_id, "requestchanges", body)


@router.post("/requests/{request_id}/retry-execution")
def retry(request: Request, request_id: str):
    bind = request.app.state.bind
    replay = execution.run(request_id, bind=bind, retry=True)
    return _response(bind, request_id, replay)


class Revision(ConfirmBody):
    @model_validator(mode="after")
    def one_source(self):
        if self.raw_text is not None:
            raise ValueError("The original source text is immutable")
        return self


@router.post("/requests/{request_id}/resubmit")
def resubmit(request: Request, request_id: str, body: Revision, x_user_id: str | None = Header(None)):
    if body.source_id is None:
        body.source_id = request_id
    with Session(request.app.state.bind, expire_on_commit=False) as session, audit.transaction(session):
        row, fields = approvals.resubmit(session, request_id, body, x_user_id)
        if isinstance(fields, AppError):
            raise fields
        return {**fields, **_detail(session, row)}