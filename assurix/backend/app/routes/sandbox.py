"""What-if evaluation. No workflow, audit, traps, approval or tool calls."""
from fastapi import APIRouter, Request

from .. import db
from ..errors import AppError
from ..schemas import SandboxInput
from ..services import policy_engine, reference_data

router = APIRouter(tags=["What-if sandbox"])


def read_snapshot(bind):
    with db.read_only(bind) as session:
        return reference_data.load(session)


@router.post("/sandbox/evaluate", response_model=policy_engine.PolicyResult,
             summary="Preview procurement policy without saving a request")
def evaluate(body: SandboxInput, request: Request):
    """Simulate a single purchase against current balances and synthetic history.

    The workflow_created decision means a workflow would be planned. This endpoint
    never creates one. All policy effects and proposed owners are hypothetical.
    Use exact IDs or case-insensitive vendor and department names.
    """
    ref = read_snapshot(request.app.state.bind)
    errors = []
    for field, index in (("vendor", ref.vendors), ("department", ref.departments)):
        if policy_engine.lookup_reference(index, getattr(body, field)) is None:
            errors.append({"field": ["body", field], "message": f"Unknown {field}"})
    if errors:
        raise AppError(422, "validation_error", "Unknown sandbox reference",
                       detail={"fields": errors})
    day = ref.as_of
    if body.approver_on_leave:
        department = policy_engine.lookup_reference(ref.departments, body.department)
        owner = ref.users.get(department["head_id"])
        if owner and owner["leave_start"]:
            day = owner["leave_start"]
    return policy_engine.evaluate_policy(policy_engine.PolicyInput(**body.model_dump(), as_of=day), ref)