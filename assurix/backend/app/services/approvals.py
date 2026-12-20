"""Human actions. All writes run under audit.transaction with a SQLite write lock."""
from sqlalchemy import select

from ..errors import AppError
from ..models import Approval, Department, Request, User, Vendor, WorkflowStep, now
from ..schemas import missing_fields
from . import audit, planner, reference_data, trap_detector, workflow_engine
from .policy_engine import PolicyInput, evaluate_policy
from .state_machine import InvalidTransition, _check_assignment, _steps, transition


def _invalid(message):
    raise AppError(422, "validation_error", message)


def _refresh(session, row):
    session.flush()
    ref = reference_data.load(session)
    inp = PolicyInput(amount=row.combined_amount or row.amount, vendor=row.vendor_id,
                      purchase_amount=row.amount, aggregated_from=tuple(row.linked_request_ids or ()),
                      department=row.department_id, requester_id=row.requester_id, as_of=row.request_date,
                      item=row.item, item_category=(row.confirmed_json or {}).get("item_category"),
                      urgent=row.urgent, urgent_reason=row.urgent_reason, quote_count=row.quotes_received)
    policy = evaluate_policy(inp, ref)
    if policy.decision != "workflow_created":
        raise AppError(409, "conflict", "Current policy requires human review")
    row.policy_result_json = policy.model_dump(mode="json")
    return inp, ref, policy


def _ensure_exception(session, row, inp, ref):
    steps = _steps(session, row)
    if any(s.key == "budget_exception_approval" for s in steps):
        return
    first = next(s for s in steps if s.key == "approval_1")
    owner = planner._finance_owner(inp, ref, exception=True)
    if not owner or owner == row.requester_id:
        raise AppError(409, "conflict", "Independent budget exception approver required")
    pos = first.sequence
    extra = WorkflowStep(request_id=row.id, key="budget_exception_approval", sequence=pos,
                         name="Budget Exception Approval", kind="approval", owner_role="Finance Head",
                         owner_user_id=owner, original_owner_id=planner._role_id(ref, "Finance Head"),
                         policy_code="P-04", depends_on=list(first.depends_on))
    session.add(extra)
    trap_detector.self_approval(session, row, extra.original_owner_id, owner, "Budget exception")
    session.flush()
    for step in steps:
        if step.sequence >= pos:
            step.sequence += 1
        if step.key.startswith("approval_"):
            step.depends_on = [*step.depends_on, extra.id]
    audit.write(session, row.id, "system", "step_planned", "P-04", {
        "reason": "Insufficient remaining budget at verification", "step_id": extra.id, "owner_id": owner})


def _complete(session, row, step, body):
    actor, data = body.actor_id, body.data
    reason = body.reason or f"Completed {step.key}"
    target = "COMPLETED"
    if step.kind != "task" or step.status not in {"READY", "IN_PROGRESS"}:
        raise InvalidTransition(step, target)
    if step.key == "quote_collection":
        count = data.get("quotes_received")
        if type(count) is not int or count < 1 or count + row.quotes_received > 2**63 - 1:
            _invalid("Supply a positive integer data.quotes_received")
        row.quotes_received += count
        step.data = {"quotes_received": row.quotes_received}
        _, _, policy = _refresh(session, row)
        audit.write(session, row.id, actor, "quotes_received", "P-02", {
            "reason": reason, "added": count, "total": row.quotes_received})
        if policy.quotes_missing:
            if step.status == "READY":
                transition(step, "IN_PROGRESS", session=session, actor=actor, reason="More quotes required")
            return AppError(422, "quotes_insufficient", "Additional verified quotes required",
                            policy_code="P-02", detail={"quotes_received": row.quotes_received,
                                                       "quotes_required": policy.quotes_required})
    elif step.key == "budget_check":
        _check_assignment(session, row, step, now())
        inp, ref, policy = _refresh(session, row)
        exception = policy.budget_status == "exception_required"
        if exception:
            _ensure_exception(session, row, inp, ref)
        step.data = {"exception": exception, "remaining": int(session.get(
            Department, row.department_id).budget_remaining)}
    elif step.key == "security_review":
        outcome = data.get("outcome")
        if outcome not in ("pass", "fail"):
            _invalid("Security review requires pass or fail")
        step.data = {"outcome": outcome}
        if outcome == "fail":
            target, reason = "BLOCKED", "security_review_failed"
    elif step.key in ("vendor_onboarding", "vendor_finance"):
        outcome = data.get("outcome")
        if outcome not in ("approved", "rejected") or not body.reason:
            _invalid("A named reviewer must confirm or reject with a reason")
        step.data = {"outcome": outcome}
        if outcome == "rejected":
            target = "REJECTED"
        elif step.key == "vendor_onboarding":
            if data.get("documents_verified") is not True:
                _invalid("Verify GST, PAN and bank proof before proceeding")
            step.data = {**step.data, "documents_verified": True}
        else:
            vendor = session.get(Vendor, row.vendor_id)
            if not vendor or vendor.status not in ("pending_onboarding", "approved"):
                raise AppError(409, "vendor_blocked", "Vendor status changed")
            vendor.status = "approved"
            row.policy_result_json = {**row.policy_result_json, "vendor_status": "approved",
                                      "decision": "vendor_onboarded", "blocking_reasons": []}
            audit.write(session, row.id, actor, "vendor_approved", "P-03",
                        {"reason": reason, "vendor_id": vendor.id})
    elif step.key != "delivery_confirmation":
        raise InvalidTransition(step, target)
    transition(step, target, session=session, actor=actor, reason=reason)
    if target == "COMPLETED":
        ref = reference_data.load(session)
        if step.key == "vendor_finance" and row.intent == "purchase":
            _refresh(session, row)
            workflow_engine.check_onboarded(session, row, ref)
        steps = planner.release_ready(session, row, ref)
        if step.key == "delivery_confirmation":
            close = next(s for s in steps if s.key == "close")
            transition(close, "COMPLETED", actor="system", reason="Delivery confirmed", session=session)
    return None


def act(session, step_id, action, body):
    step = session.get(WorkflowStep, step_id)
    if not step:
        raise AppError(404, "not_found", "Step not found")
    row = session.get(Request, step.request_id)
    actor = body.actor_id
    if step.kind == "system" or actor == "system" or not session.get(User, actor):
        raise AppError(403, "not_authorised", "A named employee is required")
    if step.status in {"PENDING", "SUPERSEDED", "BLOCKED", "ESCALATED"}:
        raise InvalidTransition(step, action)
    if actor != step.owner_user_id or (step.kind == "approval" and actor == row.requester_id):
        raise AppError(403, "not_authorised", "Only the assigned independent owner may act")
    if action == "complete":
        return row.id, False, _complete(session, row, step, body)
    if step.kind != "approval":
        raise InvalidTransition(step, action)
    if not body.reason:
        _invalid("Provide a reason for the decision")
    decision = {"approve": "approved", "reject": "rejected", "requestchanges": "changes_requested"}[action]
    old = session.scalar(select(Approval).where(Approval.step_id == step.id))
    if old:
        if (old.approver_id, old.decision, old.reason) == (actor, decision, body.reason):
            return row.id, True, None
        raise AppError(409, "conflict", "This decision has already been recorded")
    if step.status != "WAITING_APPROVAL" or row.status != "WAITING_APPROVAL":
        raise InvalidTransition(step, action)
    if action == "requestchanges":
        transition(row, "CHANGES_REQUESTED", session=session, actor=actor, reason=body.reason,
                   policy_code="P-10")
    else:
        target = "COMPLETED" if action == "approve" else "REJECTED"
        transition(step, target, actor=actor, reason=body.reason, session=session)
    audit.write(session, row.id, actor, "human_decision", step.policy_code or "P-09",
                {"step_id": step.id, "decision": decision, "reason": body.reason})
    if action == "approve":
        planner.release_ready(session, row, reference_data.load(session))
    elif row.linked_request_ids:
        workflow_engine.refresh_peers(session, row, reference_data.load(session))
    return row.id, False, None


def resubmit(session, request_id, body, actor):
    row = workflow_engine.get_request(session, request_id)
    if row.status != "CHANGES_REQUESTED":
        raise InvalidTransition(row, "PARSED")
    if not actor or actor != row.requester_id:
        raise AppError(403, "not_authorised", "Select the original requester with X-User-Id")
    if body.intent != "purchase" or body.source_id != row.id:
        _invalid("Only the original purchase can be revised")
    missing = missing_fields(body)
    if missing:
        raise AppError(422, "missing_information", "Complete the revised fields", missing_fields=missing)
    audit.write(session, row.id, actor, "revision_requested", "P-10",
                {"reason": "Request edited after changes", "previous": row.confirmed_json})
    for step in _steps(session, row):
        if step.status != "COMPLETED":
            transition(step, "SUPERSEDED", session=session, actor="system", reason="Request revised")
    transition(row, "PARSED", actor=actor, reason="Re-evaluate revised request", session=session)
    row.quotes_received = 0
    row.combined_amount = None
    row.linked_request_ids = []
    return workflow_engine.confirm(session, body, actor, revision=row)