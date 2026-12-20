"""Build the plan, then release eligible steps through the audited state machine."""
from dataclasses import replace
from types import MappingProxyType

from sqlalchemy import select

from ..models import WorkflowStep, now
from . import audit
from .policy_engine import approval_deadlines, evaluate_policy, rule_p07_delegate, rule_p08_self
from .state_machine import _steps, transition


def release_ready(session, request, ref, at=None):
    at = at or now()
    steps = _steps(session, request)
    completed = {s.id for s in steps if s.status == "COMPLETED"}
    if request.status == "BLOCKED" and request.block_reason != "vendor_pending":
        return steps
    for step in steps:
        if step.status != "PENDING" or not set(step.depends_on or ()).issubset(completed):
            continue
        if request.status == "BLOCKED" and not (
                request.block_reason == "vendor_pending" and step.key in ("vendor_onboarding", "vendor_finance")):
            continue
        if request.status not in {"IN_PROGRESS", "WAITING_APPROVAL", "BLOCKED", "APPROVED", "EXECUTING"}:
            continue
        if step.key == "po_execution" and request.status not in {"APPROVED", "EXECUTING"}:
            continue
        if step.kind == "approval":
            policy = request.policy_result_json or {}
            if policy.get("quotes_required") is None or request.quotes_received < policy["quotes_required"]:
                continue
            step.sla_due = approval_deadlines(at, ref, request.urgent)[1]
        transition(step, "READY", actor="system", reason="All dependencies satisfied",
                   session=session, at=at)
        if step.kind == "approval":
            transition(step, "WAITING_APPROVAL", actor="system", reason="Named human decision required",
                       session=session, at=at)
    return steps


def _role_id(ref, role):
    role = {"Procurement": "Procurement Officer", "IT Security": "IT Manager"}.get(role, role)
    matches = [u["id"] for u in ref.users.values() if u["role"] == role]
    return matches[0] if len(matches) == 1 else None


def _original(role, ref, req):
    if role == "Line Manager":
        return ref.users[req.requester_id]["manager_id"]
    if role == "Department Head":
        return ref.departments[req.department_id]["head_id"]
    return _role_id(ref, role)


def _finance_owner(inp, ref, exception=False):
    role = "Finance Head"
    owner = ref.users.get(_role_id(ref, role))
    if owner and exception and owner["id"] == inp.requester_id:
        owner, _ = rule_p08_self(owner, ref)
    if owner and owner["leave_start"] and owner["leave_end"] and (
            owner["leave_start"] <= inp.as_of <= owner["leave_end"]):
        owner, _, _ = rule_p07_delegate(owner, role, inp.as_of, inp, ref)
    return owner["id"] if owner else None


def plan(session, req, inp, result, ref):
    pending = result.vendor_status == "pending_onboarding"
    if pending:
        # Preview prerequisites on a detached copy only. The real vendor stays pending.
        vendors = {key: ({**v, "status": "approved"} if v["id"] == req.vendor_id else v)
                   for key, v in ref.vendors.items()}
        result = evaluate_policy(inp, replace(ref, vendors=MappingProxyType(vendors)))
        if result.decision != "workflow_created":
            return False
    items = []

    def add(key, kind, role, owner, code, original=None):
        items.append((key, kind, role, owner, code, original or owner))

    procurement = _role_id(ref, "Procurement")
    if pending:
        officer = procurement if procurement != req.requester_id else _role_id(ref, "Procurement Head")
        controller = _role_id(ref, "Finance Controller")
        if controller == req.requester_id:
            controller = _role_id(ref, "Finance Head")
        add("vendor_onboarding", "task", "Procurement", officer, "P-03")
        add("vendor_finance", "task", "Finance", controller, "P-03")
    if result.quotes_required:
        add("quote_collection", "task", "Procurement", procurement, "P-02")
    finance = _role_id(ref, "Finance Head")
    add("budget_check", "task", "Finance Head", _finance_owner(inp, ref), "P-04", finance)
    if result.security_review_required:
        add("security_review", "task", "IT Security", _role_id(ref, "IT Security"), "P-03")
    if result.budget_status == "exception_required":
        add("budget_exception_approval", "approval", "Finance Head",
            _finance_owner(inp, ref, exception=True), "P-04", finance)
    prerequisite_count = len(items)
    for i, role in enumerate(result.approvers, 1):
        add(f"approval_{i}", "approval", role, result.proposed_owner_ids[i-1], "P-01",
            _original(role, ref, req))
    add("po_execution", "system", "System", None, "P-09")
    add("delivery_confirmation", "task", "Requester", req.requester_id, "P-09")
    add("close", "system", "System", None, "P-10")
    if any(kind != "system" and (not owner or (kind == "approval" and owner == req.requester_id))
           for _, kind, _, owner, _, _ in items):
        return False
    ids = []
    for index, (key, kind, role, owner, code, original) in enumerate(items, 1):
        dependencies = ids[-1:]
        if key.startswith("approval_"):
            dependencies = list(dict.fromkeys(ids[:prerequisite_count] + dependencies))
        step = WorkflowStep(request_id=req.id, sequence=index, key=key, kind=kind,
                            name=key.replace("_", " ").title(), owner_role=role,
                            owner_user_id=owner, original_owner_id=original,
                            policy_code=code, depends_on=dependencies)
        session.add(step)
        session.flush()
        ids.append(step.id)
        if index == 1:
            req.confirmed_json = {**(req.confirmed_json or {}), "plan_start_id": step.id}
        routing_code = code if owner == original else ("P-08" if original == req.requester_id else "P-07")
        audit.write(session, req.id, "system", "step_planned", routing_code, {
            "reason": "Sequential policy plan", "step_id": step.id, "key": key,
            "owner_id": owner, "original_owner_id": original, "depends_on": dependencies,
        })
    return True