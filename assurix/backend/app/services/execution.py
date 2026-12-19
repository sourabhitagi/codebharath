"""Execute only a fully approved plan and resume failed calls with stable keys."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import db, tools_client
from ..errors import AppError
from ..models import Approval, Department, Request, User, Vendor
from . import audit, planner, reference_data
from .state_machine import InvalidTransition, _steps, transition


def _require(ok, message, code="P-09"):
    if not ok:
        raise AppError(409, "conflict", message, policy_code=code)


def _evidence(session, row, steps):
    by_key = {s.key: s for s in steps}
    policy = row.policy_result_json or {}
    _require(policy.get("decision") == "workflow_created" and row.amount and row.amount > 0
             and row.item and row.quantity and row.quantity > 0, "Missing valid purchase policy")
    vendor = session.get(Vendor, row.vendor_id) if row.vendor_id else None
    _require(vendor and vendor.status == "approved", "An approved vendor is required", "P-03")
    required = policy.get("quotes_required")
    _require(required is not None and row.quotes_received >= required,
             "Verified quotes are missing", "P-02")
    if required:
        _require("quote_collection" in by_key and by_key["quote_collection"].status == "COMPLETED",
                 "Quote collection incomplete", "P-02")
    budget = by_key.get("budget_check")
    _require(budget and budget.status == "COMPLETED" and "exception" in budget.data,
             "Budget check incomplete", "P-04")
    if policy.get("security_review_required"):
        security = by_key.get("security_review")
        _require(security and security.status == "COMPLETED" and security.data.get("outcome") == "pass",
                 "Security review incomplete", "P-03")
    if budget.data["exception"] or policy.get("budget_status") == "exception_required":
        _require("budget_exception_approval" in by_key and
                 by_key["budget_exception_approval"].kind == "approval",
                 "Budget exception approval missing", "P-04")
    roles = [s.owner_role for s in steps if s.key.startswith("approval_") and s.kind == "approval"]
    _require(roles and roles == policy.get("approvers"), "Approval chain does not match policy")
    people = []
    for step in steps:
        if step.kind != "approval":
            continue
        record = session.scalar(select(Approval).where(Approval.step_id == step.id))
        _require(step.status == "COMPLETED" and record and record.decision == "approved"
                 and record.approver_id == step.owner_user_id and record.approver_id != row.requester_id
                 and record.reason and record.reason.strip(), "Missing authorized approval")
        person = session.get(User, record.approver_id)
        _require(person and person.name.strip(), "A named human approver is required")
        people.append({"id": person.id, "name": person.name})
    po = by_key.get("po_execution")
    _require(po and po.kind == "system" and po.status in {"READY", "BLOCKED"},
             "PO execution step unavailable")
    return po, people, by_key


def _reserve(session, row, po, steps):
    if po.data.get("reserved_inr") is not None:
        _require(po.data["reserved_inr"] == row.amount, "Reservation mismatch", "P-04")
        return
    department = session.get(Department, row.department_id)
    remaining = department.budget_remaining
    _require(remaining is not None, "Missing budget", "P-04")
    exception = steps.get("budget_exception_approval")
    _require(remaining >= row.amount or (exception and exception.kind == "approval"
             and exception.status == "COMPLETED"), "Budget changed. Finance review required", "P-04")
    department.budget_remaining = remaining - row.amount
    po.data = {**po.data, "reserved_inr": int(row.amount)}
    audit.write(session, row.id, "system", "budget_reserved", "P-04", {
        "reason": "Reserve once before execution", "amount": int(row.amount),
        "remaining": int(department.budget_remaining)})


def run(request_id, *, bind=db.engine, retry=False):
    failure = None
    with Session(bind) as session, audit.transaction(session):
        row = session.get(Request, request_id)
        if not row:
            raise AppError(404, "not_found", "Request not found")
        if row.status in {"EXECUTING", "COMPLETED"}:
            if not any(s.key == "po_execution" and s.status == "COMPLETED" for s in _steps(session, row)):
                raise InvalidTransition(row, "EXECUTING")
            return True
        failed = row.status == "BLOCKED" and row.block_reason == "tool_failure"
        if row.status != "APPROVED" and not (retry and failed):
            raise InvalidTransition(row, "EXECUTING")
        po, people, steps = _evidence(session, row, _steps(session, row))
        _reserve(session, row, po, steps)
        transition(row, "EXECUTING", session=session, actor="system", policy_code="P-09",
                   reason="Retry failed execution" if failed else "Named approvals verified")
        if failed:
            transition(po, "READY", session=session, actor="system", reason="Retry failed tools")
        base = dict(request_id=row.id, requester_id=row.requester_id,
                    approved_by=[p["id"] for p in people])
        payloads = {
            "notify": dict(recipient=row.requester_id, message=f"Purchase {row.id} approved"),
            "email": dict(recipient=row.vendor_name, subject=f"Purchase {row.id}",
                          message=f"Approved purchase of {row.quantity} x {row.item}"),
            "po": dict(vendor_id=row.vendor_id, item=row.item, quantity=row.quantity, amount=int(row.amount)),
        }
        for tool, fields in payloads.items():
            payload = dict(**base, **fields, idempotency_key=f"{tool.upper()}-{row.id}")
            receipt = tools_client.call(session, row, tool, payload)
            if receipt.status != "success":
                transition(po, "BLOCKED", actor="system", reason="tool_failure", session=session)
                failure = AppError(502, "tool_failure", receipt.error, policy_code="P-09",
                                   detail={"request_id": row.id, "tool": tool, "status": row.status})
                break
        else:
            po.data = {**po.data, "po_id": receipt.result["po_id"], "approved_by": people[-1],
                       "approval_chain": people}
            transition(po, "COMPLETED", session=session, actor="system", reason="Mock PO confirmed")
            planner.release_ready(session, row, reference_data.load(session))
    # Return failure only after committing the failure evidence and reservation.
    if failure:
        raise failure
    return False