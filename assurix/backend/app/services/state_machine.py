"""Guarded state changes. Use audit.transaction(session) around the whole action."""
from datetime import timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import object_session

from ..errors import AppError
from ..models import Approval, Delegation, Request, User, WorkflowStep, now
from . import audit


REQUEST_TRANSITIONS = {
    "SUBMITTED": {"PARSED", "BLOCKED"},
    "PARSED": {"POLICY_CHECKED", "COMPLETED", "BLOCKED"},
    "POLICY_CHECKED": {"IN_PROGRESS", "BLOCKED"},
    "IN_PROGRESS": {"WAITING_APPROVAL", "BLOCKED", "COMPLETED", "REJECTED"},
    "WAITING_APPROVAL": {"IN_PROGRESS", "APPROVED", "REJECTED", "CHANGES_REQUESTED", "BLOCKED"},
    "CHANGES_REQUESTED": {"PARSED", "IN_PROGRESS", "BLOCKED"},
    "APPROVED": {"EXECUTING", "BLOCKED"},
    "EXECUTING": {"COMPLETED", "BLOCKED"},
    "BLOCKED": {"IN_PROGRESS", "EXECUTING", "REJECTED"},
    "REJECTED": set(),
    "COMPLETED": set(),
}

STEP_TRANSITIONS = {
    "PENDING": {"READY", "SUPERSEDED"},
    "READY": {"IN_PROGRESS", "WAITING_APPROVAL", "COMPLETED", "BLOCKED", "REJECTED", "SUPERSEDED"},
    "IN_PROGRESS": {"COMPLETED", "BLOCKED", "REJECTED", "SUPERSEDED"},
    "WAITING_APPROVAL": {"COMPLETED", "REJECTED", "ESCALATED", "BLOCKED", "SUPERSEDED"},
    "ESCALATED": {"WAITING_APPROVAL", "SUPERSEDED"},
    "BLOCKED": {"READY", "SUPERSEDED"},
    "COMPLETED": set(), "REJECTED": set(), "SUPERSEDED": set(),
}


class InvalidTransition(AppError):
    def __init__(self, entity, target, message="Invalid state transition"):
        super().__init__(409, "invalid_transition", message,
                         detail={"from": entity.status, "to": target})


def _steps(session, request):
    steps = session.scalars(select(WorkflowStep).where(
        WorkflowStep.request_id == request.id, WorkflowStep.status != "SUPERSEDED"
    ).order_by(WorkflowStep.sequence, WorkflowStep.id)).all()
    # Completed steps stay visible in history but cannot authorize a later revision.
    first = (request.confirmed_json or {}).get("plan_start_id", 0)
    return [s for s in steps if s.id >= first]


def derive_request_status(request, steps):
    """Called after a step change. Preserve holds until their specific release action."""
    active = [s for s in steps if s.status != "SUPERSEDED"]
    if request.status in {"COMPLETED", "REJECTED", "CHANGES_REQUESTED"}:
        return request.status
    if any(s.status == "REJECTED" for s in active):
        return "REJECTED"
    if any(s.status == "BLOCKED" for s in active):
        return "BLOCKED"
    if request.intent == "vendor_onboarding" and [s.key for s in active] == ["vendor_onboarding", "vendor_finance"]:
        if all(s.status == "COMPLETED" for s in active):
            return "COMPLETED"
    if request.status == "BLOCKED":
        reviews = [s for s in active if s.key in ("vendor_onboarding", "vendor_finance")]
        if request.block_reason == "vendor_pending" and reviews and all(s.status == "COMPLETED" for s in reviews):
            return "IN_PROGRESS"
        return "BLOCKED"
    if request.status == "EXECUTING":
        if any(s.key == "close" for s in active) and all(s.status == "COMPLETED" for s in active):
            return "COMPLETED"
        return "EXECUTING"
    if request.status == "APPROVED":
        return "APPROVED"
    approvals = [s for s in active if s.kind == "approval"]
    if any(s.status in {"WAITING_APPROVAL", "ESCALATED"} for s in approvals):
        return "WAITING_APPROVAL"
    if approvals and all(s.status == "COMPLETED" for s in approvals):
        return "APPROVED"
    return "IN_PROGRESS"


def _require_owner(session, request, step, actor):
    if step.kind == "system":
        allowed = actor == "system"
    else:
        allowed = actor != "system" and actor == step.owner_user_id and session.get(User, actor)
    if not allowed:
        raise AppError(403, "not_authorised", "Only the assigned owner can act on this step")
    if step.kind == "approval" and actor == request.requester_id:
        raise AppError(403, "not_authorised", "Requester cannot decide their own approval",
                       policy_code="P-08")


def _check_assignment(session, request, step, at):
    """Validate persisted routing. Never select a substitute or approve automatically."""
    owner = session.get(User, step.owner_user_id) if step.owner_user_id else None
    # The synthetic company uses Asia/Kolkata calendar dates for leave and grants.
    day = request.request_date if request.source_id and not (step.data or {}).get("escalated_from") else (at + timedelta(hours=5, minutes=30)).date()
    denied = AppError(403, "not_authorised", "Approval assignment requires human resolution",
                      policy_code="P-07")
    if not owner or (owner.leave_start and owner.leave_end and owner.leave_start <= day <= owner.leave_end):
        raise denied
    previous = (step.data or {}).get("escalated_from") or step.original_owner_id
    if not previous or previous == owner.id:
        return
    original = session.get(User, previous)
    if original and original.manager_id == owner.id:
        return
    scope = {"Line Manager": "line_manager_approval", "Department Head": "department_approval",
             "Finance Head": "finance_approval"}.get(step.owner_role)
    grant = session.scalar(select(Delegation).where(
        Delegation.approver_id == previous, Delegation.delegate_id == owner.id,
        Delegation.valid_from <= day, Delegation.valid_to >= day, Delegation.scope.in_((scope, "leave_approval"))))
    if not grant:
        raise denied


def _check_dependencies(step, steps, target):
    complete = {s.id for s in steps if s.status == "COMPLETED"}
    if not set(step.depends_on or ()).issubset(complete):
        raise InvalidTransition(step, target, "Dependencies must be completed on this request")
    if step.kind == "approval" and any(
            s.sequence < step.sequence and s.status != "COMPLETED" for s in steps):
        raise InvalidTransition(step, target, "Previous approval or prerequisite incomplete")


def _decision(session, step, actor, reason, decision):
    session.add(Approval(step_id=step.id, approver_id=actor, reason=reason, decision=decision))


def _guard_request(session, request, steps, target, actor, reason, at):
    def require(condition, message):
        if not condition:
            raise InvalidTransition(request, target, message)

    if target == "COMPLETED" and request.status == "PARSED":
        require(request.intent in {"policy_question", "follow_up"} and not steps,
                "Only a policy question or linked follow-up can finish after parsing")
        if request.intent == "follow_up":
            require(request.linked_request_ids, "A follow-up needs an original request")
    elif target in {"APPROVED", "WAITING_APPROVAL", "REJECTED", "COMPLETED"}:
        require(derive_request_status(request, steps) == target, "Step evidence is missing")
    if target in {"APPROVED", "EXECUTING"}:
        approvals = [s for s in steps if s.kind == "approval"]
        confirmed = set(session.scalars(select(Approval.step_id).join(
            WorkflowStep, WorkflowStep.id == Approval.step_id).where(
                WorkflowStep.request_id == request.id, Approval.decision == "approved",
                Approval.approver_id == WorkflowStep.owner_user_id,
                Approval.approver_id != request.requester_id)))
        require(approvals and all(s.status == "COMPLETED" and s.id in confirmed for s in approvals),
                "Named human approval evidence required")
        require(any(s.key.startswith("approval_") for s in approvals),
                "A budget exception alone cannot authorize execution")
    if target == "CHANGES_REQUESTED":
        waiting = [s for s in steps if s.kind == "approval" and s.status == "WAITING_APPROVAL"]
        require(len(waiting) == 1, "Expected one waiting approval")
        _require_owner(session, request, waiting[0], actor)
        _check_assignment(session, request, waiting[0], at)
        _decision(session, waiting[0], actor, reason, "changes_requested")
    if request.status == "BLOCKED":
        if target == "EXECUTING":
            require(request.block_reason == "tool_failure" and actor == "system",
                    "Only failed tool execution can be retried")
        elif target == "IN_PROGRESS":
            require(request.block_reason != "tool_failure" and
                    derive_request_status(request, steps) == "IN_PROGRESS",
                    "The blocking condition has not been resolved")
    if request.status == "WAITING_APPROVAL" and target == "IN_PROGRESS":
        require(derive_request_status(request, steps) == target, "Approval is still pending")
    if request.status == "CHANGES_REQUESTED" and target in {"IN_PROGRESS", "PARSED"}:
        require(all(s.status == "COMPLETED" for s in steps), "Supersede old open steps first")
    if target == "EXECUTING" and actor != "system":
        raise AppError(403, "not_authorised", "Only the engine can begin execution")
    if target == "BLOCKED":
        if reason == "tool_failure":
            require(request.status == "EXECUTING" and actor == "system",
                    "Only an executing system action can record a tool failure")
        request.block_reason = reason
    elif request.status == "BLOCKED":
        request.block_reason = None


def _guard_step(session, request, step, steps, target, actor, reason, at):
    def require(condition, message):
        if not condition:
            raise InvalidTransition(step, target, message)

    if target == "SUPERSEDED":
        require(request.status == "CHANGES_REQUESTED" and actor == "system",
                "Only a resubmission can supersede open steps")
        return
    if request.status == "BLOCKED":
        require(request.block_reason == "vendor_pending" and step.key in ("vendor_onboarding", "vendor_finance"),
                "Request is blocked")
    else:
        require(request.status in {"IN_PROGRESS", "WAITING_APPROVAL", "APPROVED", "EXECUTING"},
                "Inactive request")
    if step.key in {"po_execution", "delivery_confirmation", "close"}:
        require(request.status == "EXECUTING" or
                (step.key == "po_execution" and target == "READY" and request.status == "APPROVED"),
                "Execution has not started")
    else:
        require(request.status not in {"APPROVED", "EXECUTING"}, "Approval phase is closed")
    if target != "BLOCKED":
        _check_dependencies(step, steps, target)
    if target in {"READY", "WAITING_APPROVAL", "ESCALATED"}:
        require(actor == "system", "Only the engine can route a step")
    if target == "WAITING_APPROVAL":
        require(step.kind == "approval" and step.owner_user_id and
                step.owner_user_id != request.requester_id, "Named independent approver required")
        if step.status == "ESCALATED":
            require(step.owner_user_id != (step.data or {}).get("escalated_from"),
                    "Escalation needs a new owner")
        _check_assignment(session, request, step, at)
    if target == "ESCALATED":
        require(step.kind == "approval" and step.sla_due and step.sla_due < at,
                "Approval deadline has not passed")
        step.data = {**(step.data or {}), "escalated_from": step.owner_user_id}
        step.original_owner_id = step.original_owner_id or step.owner_user_id
    if target == "IN_PROGRESS":
        require(step.kind != "approval", "Approval must enter WAITING_APPROVAL")
    if target in {"IN_PROGRESS", "COMPLETED", "REJECTED"} or (target == "BLOCKED" and actor != "system"):
        _require_owner(session, request, step, actor)
    if target in {"COMPLETED", "REJECTED"}:
        if step.kind == "approval":
            require(step.status == request.status == "WAITING_APPROVAL",
                    "A human decision requires a waiting approval")
            _check_assignment(session, request, step, at)
            required = (request.policy_result_json or {}).get("quotes_required")
            if target == "COMPLETED" and (required is None or request.quotes_received < required):
                raise AppError(422, "quotes_insufficient", "Verified quote requirement not met",
                               policy_code="P-02")
            _decision(session, step, actor, reason, "approved" if target == "COMPLETED" else "rejected")
        elif target == "REJECTED":
            require(step.key in ("vendor_onboarding", "vendor_finance") and (request.status == "BLOCKED" or request.intent == "vendor_onboarding"),
                    "Only onboarding or approval steps can reject")


def _record(session, entity, target, actor, reason, code, at):
    is_step = isinstance(entity, WorkflowStep)
    evidence = {"from": entity.status, "to": target, "reason": reason}
    if is_step:
        evidence.update(step_id=entity.id, key=entity.key, owner_id=entity.owner_user_id)
        if entity.status == "ESCALATED":
            evidence["previous_owner_id"] = entity.data["escalated_from"]
        if target == "READY":
            entity.ready_at = at
        if target in {"COMPLETED", "REJECTED"}:
            entity.completed_at = at
    entity.status = target
    return audit.write(session, entity.request_id if is_step else entity.id, actor,
                       "step_transition" if is_step else "request_transition", code, evidence)


def reopen_for_split(session, request, trigger_id):
    """Atomic P-05 revision. Do not derive intermediate states from a retiring plan."""
    if request.status not in {"IN_PROGRESS", "WAITING_APPROVAL", "APPROVED"}:
        raise InvalidTransition(request, "PARSED")
    steps = _steps(session, request)
    if not steps or any(s.key == "po_execution" and (s.status == "COMPLETED" or
            (s.data or {}).get("reserved_inr") is not None) for s in steps):
        raise InvalidTransition(request, "PARSED", "Cannot replace an executed plan")
    reason = f"Recalculate split purchase after {trigger_id}"
    at = now()
    audit.write(session, request.id, "system", "split_replan", "P-05", {
        "reason": reason, "prior_policy": request.policy_result_json,
        "previous_links": request.linked_request_ids, "prior_quotes": request.quotes_received})
    for step in steps:
        if step.status == "COMPLETED":
            continue
        if "SUPERSEDED" not in STEP_TRANSITIONS[step.status]:
            raise InvalidTransition(step, "SUPERSEDED")
        _record(session, step, "SUPERSEDED", "system", reason, "P-05", at)
    request.quotes_received = 0
    _record(session, request, "PARSED", "system", reason, "P-05", at)


def transition(entity, to_status, *, actor, reason, policy_code=None, session, at=None):
    """Flush changes and audit events together. The outer transaction owns commit."""
    is_step = isinstance(entity, WorkflowStep)
    if not isinstance(entity, (Request, WorkflowStep)) or object_session(entity) is not session:
        raise ValueError("Load the request or step in the current session")
    if not isinstance(reason, str) or not reason.strip():
        raise AppError(422, "validation_error", "A reason is required", policy_code="P-10")
    reason = reason.strip()
    at = at or now()
    if at.tzinfo:
        at = at.astimezone(timezone.utc).replace(tzinfo=None)
    if actor != "system" and (not actor or session.get(User, actor) is None):
        raise AppError(403, "not_authorised", "Unknown actor")
    graph = STEP_TRANSITIONS if is_step else REQUEST_TRANSITIONS
    if to_status not in graph.get(entity.status, set()):
        raise InvalidTransition(entity, to_status)
    request = session.get(Request, entity.request_id) if is_step else entity
    code = policy_code or (entity.policy_code if is_step else None) or "P-10"
    if not policy_code and is_step and (to_status == "ESCALATED" or entity.status == "ESCALATED"):
        code = "P-06"
    for row in ([request, entity] if is_step else [request]):
        model = type(row)
        with session.no_autoflush:
            stored = session.scalar(select(model.status).where(model.id == row.id))
        if stored != row.status:
            raise InvalidTransition(entity, to_status, "Reload stale state before transitioning")
    steps = _steps(session, request)
    if is_step:
        _guard_step(session, request, entity, steps, to_status, actor, reason, at)
    else:
        _guard_request(session, request, steps, to_status, actor, reason, at)
    entry = _record(session, entity, to_status, actor, reason, code, at)
    if is_step:
        derived = derive_request_status(request, steps)
        if derived != request.status:
            transition(request, derived, actor=actor, reason=reason, policy_code=code,
                       session=session, at=at)
    return entry