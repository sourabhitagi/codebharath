"""P-06 scans are explicit. Only a human action can decide an approval."""
from datetime import datetime, timedelta

from sqlalchemy import select

from .. import tools_client
from ..models import Request, WorkflowStep
from . import audit, reference_data
from .policy_engine import approval_deadlines
from .state_machine import transition

SCOPES = {"Department Head": "department_approval", "Line Manager": "line_manager_approval",
          "Finance Head": "finance_approval"}


def _replacement(ref, row, step, at):
    owner = ref.users.get(step.owner_user_id)
    if not owner:
        return None, None
    day = (at + timedelta(hours=5, minutes=30)).date()
    visited = set(step.data.get("previous_owners", []))
    visited.update((row.requester_id, step.owner_user_id, step.original_owner_id))

    def available(uid):
        person = ref.users.get(uid)
        if uid in visited or not person:
            return False
        return not (person["leave_start"] and person["leave_end"]
                    and person["leave_start"] <= day <= person["leave_end"])

    if available(owner["manager_id"]):
        return owner["manager_id"], "manager"
    delegate = owner["delegate_id"]
    if available(delegate) and any(
        g["approver_id"] == owner["id"] and g["delegate_id"] == delegate
        and g["scope"] == SCOPES.get(step.owner_role)
        and g["valid_from"] <= day <= g["valid_to"] for g in ref.delegations
    ):
        return delegate, "active_delegate"
    return None, None


def _notify(session, row, step, purpose, at, report):
    owner = step.owner_user_id
    key = f"SLA-{row.id}-{step.id}-{owner}-{purpose}"
    receipt = tools_client.call(session, row, "notify", dict(
        request_id=row.id, requester_id=row.requester_id, recipient=owner,
        idempotency_key=key, purpose=purpose,
        message=f"{row.id} {step.key}: {purpose}. A human decision is required."))
    if receipt.status != "success":
        report["failed_notifications"].append({"step_id": step.id, "purpose": purpose,
                                               "owner_id": owner, "error": receipt.error})
        return False
    audit.write(session, row.id, "system", f"{purpose}_sent", "P-06", {
        "step_id": step.id, "owner_id": owner, "reason": "Approval awaiting a human decision",
        "scan_at": at.isoformat() + "Z", "idempotency_key": key})
    return True


def _scan_step(session, row, step, ref, at, report):
    state = dict(step.data or {})
    start = datetime.fromisoformat(state["assigned_at"]) if state.get("assigned_at") else step.ready_at
    if not start or not step.sla_due or at < start:
        return
    reminder, _ = approval_deadlines(start, ref, row.urgent)
    if at <= step.sla_due:
        if state.get("pending_escalation_notice"):
            if not _notify(session, row, step, "escalation", at, report):
                return
            state.pop("pending_escalation_notice")
            report["escalation_notices"] += 1
        if at >= reminder and not state.get("reminded_at"):
            if _notify(session, row, step, "reminder", at, report):
                state["reminded_at"] = at.isoformat()
                report["reminders_sent"] += 1
        step.data = state
        return

    previous = step.owner_user_id
    candidate, reason = _replacement(ref, row, step, at)
    if not candidate:
        report["needs_human_review"].append({"step_id": step.id, "request_id": row.id,
                                              "owner_id": previous})
        if not state.get("needs_human_review"):
            audit.write(session, row.id, "system", "escalation_unresolved", "P-06", {
                "step_id": step.id, "owner_id": previous, "scan_at": at.isoformat() + "Z",
                "reason": "No eligible delegate or manager. Human resolution required."})
            step.data = {**state, "needs_human_review": True}
        if not state.get("reminded_at") and _notify(session, row, step, "reminder", at, report):
            step.data = {**step.data, "reminded_at": at.isoformat()}
            report["reminders_sent"] += 1
        return

    deadline = step.sla_due
    transition(step, "ESCALATED", actor="system", reason="Approval SLA exceeded",
               policy_code="P-06", session=session, at=at)
    step.owner_user_id = candidate
    step.sla_due = approval_deadlines(at, ref, row.urgent)[1]
    step.data = {**step.data, "escalated_from": previous, "assigned_at": at.isoformat(), "reminded_at": None,
                 "previous_owners": [*state.get("previous_owners", []), previous],
                 "needs_human_review": False}
    transition(step, "WAITING_APPROVAL", actor="system", reason=reason,
               policy_code="P-06", session=session, at=at)
    event = dict(request_id=row.id, step_id=step.id, previous_owner_id=previous,
                 previous_assigned_at=start.isoformat() + "Z",
                 owner_id=candidate, reason=reason, previous_due=deadline.isoformat() + "Z",
                 sla_due=step.sla_due.isoformat() + "Z", scan_at=at.isoformat() + "Z")
    audit.write(session, row.id, "system", "approval_rerouted", "P-06", event)
    report["rerouted"].append(event)
    delivered = _notify(session, row, step, "escalation", at, report)
    step.data = {**step.data, "pending_escalation_notice": not delivered}
    report["escalation_notices"] += int(delivered)


def scan(session, at):
    pairs = session.execute(select(Request, WorkflowStep).join(
        WorkflowStep, Request.id == WorkflowStep.request_id).where(
            Request.status == "WAITING_APPROVAL", WorkflowStep.kind == "approval",
            WorkflowStep.status == "WAITING_APPROVAL").order_by(WorkflowStep.id)).all()
    report = dict(as_of=at.isoformat() + "Z", scanned=len(pairs), reminders_sent=0,
                  escalations=0, escalation_notices=0, rerouted=[], needs_human_review=[],
                  failed_notifications=[])
    if not pairs:
        return report
    ref = reference_data.load(session)
    for row, step in pairs:
        _scan_step(session, row, step, ref, at, report)
    report["escalations"] = len(report["rerouted"])
    return report