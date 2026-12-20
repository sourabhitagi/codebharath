"""Parse and confirm purchases, without approving or invoking tools."""
import re
from datetime import timedelta

from sqlalchemy import select

from .. import ai_adapter, config, tools_client
from ..errors import AppError
from ..models import Request, User, Vendor, WorkflowStep, now
from ..schemas import missing_fields
from . import allocation, audit, reference_data, trap_detector as traps
from .planner import plan, release_ready, _finance_owner, _original, _role_id
from .policy_engine import PolicyInput, evaluate_policy
from .state_machine import transition, reopen_for_split


def get_request(session, rid):
    row = session.get(Request, rid)
    if not row:
        raise AppError(404, "not_found", "Request not found")
    return row


def _source(session, source_id):
    row = session.scalar(select(Request).where(Request.source_id == source_id))
    if not row:
        raise AppError(404, "not_found", "Inbox source not found")
    if row.status not in {"SUBMITTED", "PARSED"}:
        raise AppError(409, "conflict", "This source has already been processed",
                       detail={"request_id": row.id, "status": row.status})
    return row


def _user(session, user_id):
    user = session.get(User, user_id) if user_id else None
    if not user:
        raise AppError(403, "not_authorised", "Select a valid employee with X-User-Id")
    return user


def _today():
    return config.DEMO_NOW or (now() + timedelta(hours=5, minutes=30)).date()


def _move(session, row, target, reason, policy="P-10"):
    transition(row, target, session=session, reason=reason, actor="system", policy_code=policy)


def parse(session, body, user_id=None):
    row = _source(session, body.source_id) if body.source_id else None
    user = _user(session, row.requester_id if row else user_id) if row or user_id else None
    fields = ai_adapter.parse_request(row.raw_text if row else body.raw_text, session)
    if row:
        row.parsed_json = fields
        if row.status == "SUBMITTED":
            _move(session, row, "PARSED", "Suggestions prepared for human confirmation")
        audit.write(session, row.id, "system", "parsed", "P-10",
                    {"reason": "Awaiting confirmation", "parsed_by": fields["parsed_by"]})
    return {**fields, "source_id": body.source_id,
            "requester": {"id": user.id, "name": user.name, "department": user.department} if user else None,
            "request_date": row.request_date if row else _today()}


def _new(session, body, user_id):
    user = _user(session, user_id)
    numbers = (int(r[1:]) for r in session.scalars(select(Request.id)) if re.fullmatch(r"R\d+", r))
    row = Request(id=f"R{max(numbers, default=0)+1:03}", raw_text=body.raw_text,
                  requester_id=user.id, department=user.department, department_id=user.department_id,
                  request_date=_today())
    session.add(row)
    session.flush()
    return row


def _link(session, row, original):
    row.intent = "follow_up"
    row.linked_request_ids = [original.id]
    row.combined_amount = None
    row.policy_result_json = None
    _move(session, row, "COMPLETED", f"Follow-up linked to {original.id}")
    return row, dict(decision="follow_up_linked", original_request_id=original.id,
                     original_status=original.status)


def confirm(session, body, user_id=None, *, revision=None):
    ref = None
    candidate = None
    if body.vendor and body.intent in ("purchase", "vendor_onboarding"):
        ref = reference_data.load(session)
        index = ref.vendors
        candidate = index.get(body.vendor) or index.get(body.vendor.casefold())
    blacklisted = candidate and candidate["status"] == "blacklisted"
    if not body.source_id and missing_fields(body) and not blacklisted:
        raise AppError(422, "missing_information", "Complete the purchase fields before submission",
                       missing_fields=missing_fields(body), policy_code="P-10")
    row = revision or (_source(session, body.source_id) if body.source_id else _new(session, body, user_id))
    if row.status == "SUBMITTED":
        _move(session, row, "PARSED", "Fields submitted for validation")
    missing = missing_fields(body)
    if missing and not blacklisted:
        audit.write(session, row.id, "system", "missing_information",
                    "P-06" if missing == ["urgent_reason"] else "P-10",
                    {"reason": "Required fields missing", "missing_fields": missing})
        # Return the error after the surrounding transaction commits the PARSED state.
        return row, AppError(422, "missing_information", "Required fields: " + ", ".join(missing),
                             missing_fields=missing, policy_code="P-06" if missing == ["urgent_reason"] else "P-10",
                             detail={"request_id": row.id})
    original = None
    if body.intent == "follow_up":
        original, link_alert = traps.duplicate(session, row, body.item, follow_up=True)
        if not original:
            raise AppError(422, "missing_information", "Identify one open original request",
                                 missing_fields=["original_request_id"], policy_code="P-10")
    row.intent = body.intent
    row.confirmed_json = body.model_dump(exclude={"raw_text", "source_id", "amount"})
    audit.write(session, row.id, _user(session, user_id).id if user_id else "system", "fields_confirmed", "P-10",
                {"reason": "Explicit confirmation submitted", "intent": row.intent})
    if row.intent == "policy_question":
        traps.persist(session, row, traps.text_alerts(row.raw_text)[0])
        matches = ai_adapter.search_policies({"raw_text": row.raw_text}, session)
        answer = matches[0]["text"] if matches else "No matching policy found."
        _move(session, row, "COMPLETED", "Policy lookup only", matches[0]["code"] if matches else "P-10")
        return row, dict(decision="policy_question", answer=answer, matched_policies=matches)
    if original:
        traps.persist(session, row, [*traps.text_alerts(row.raw_text)[0], link_alert])
        return _link(session, row, original)

    if row.intent == "vendor_onboarding" and not blacklisted:
        return _onboarding(session, row, body.vendor, candidate)
    row.item, row.quantity, row.amount = body.item, body.quantity, body.estimated_cost
    row.reason, row.urgent, row.urgent_reason = body.reason, body.urgent, body.urgent_reason
    ref = ref or reference_data.load(session)
    vendor = ref.vendors.get(body.vendor) or ref.vendors.get(body.vendor.casefold())
    row.vendor_id = vendor["id"] if vendor else None
    row.vendor_name = vendor["name"] if vendor else body.vendor
    alerts, effects = traps.scan(session, row, ref)
    traps.persist(session, row, alerts)
    if effects.stop_as_duplicate:
        return _link(session, row, get_request(session, effects.linked_request_ids[0]))
    # A linked follow-up consumes no additional units.
    if not blacklisted:
        allocation.enforce(session, row)
    row.linked_request_ids = list(effects.linked_request_ids)
    row.combined_amount = effects.combined_amount
    response = _apply_policy(session, row, ref)
    if row.status in ref.rules["P-05"]["active_statuses"]:
        refresh_peers(session, row, ref)
    return response


def _onboarding(session, row, name, candidate):
    """Onboarding never creates a purchase or debits a budget."""
    if candidate and candidate["status"] == "approved":
        raise AppError(409, "conflict", "Vendor is already approved")
    ref = reference_data.load(session)
    vendor = session.get(Vendor, candidate["id"]) if candidate else None
    if not vendor:
        vendor = Vendor(id="NEW-" + row.id, name=name, status="pending_onboarding")
        session.add(vendor)
        session.flush()
    row.vendor_id, row.vendor_name = vendor.id, vendor.name
    row.policy_result_json = dict(decision="paused", vendor_status=vendor.status,
        policy_codes=["P-03", "P-09"], blocking_reasons=[
            "Verify GST certificate, PAN and bank proof. Procurement and Finance must confirm."])
    _move(session, row, "POLICY_CHECKED", "Vendor review only", "P-03")
    prior = []
    for i, (key, role, label) in enumerate([
            ("vendor_onboarding", "Procurement Head", "Verify GST, PAN and bank proof"),
            ("vendor_finance", "Finance Head", "Confirm vendor onboarding")], 1):
        owner = _role_id(ref, role)
        if not owner or owner == row.requester_id:
            raise AppError(409, "conflict", "Independent vendor reviewer required")
        task = WorkflowStep(request_id=row.id, sequence=i, key=key, kind="task", name=label,
            owner_role=role, owner_user_id=owner, original_owner_id=owner, policy_code="P-03",
            depends_on=prior)
        session.add(task)
        session.flush()
        prior = [task.id]
    _move(session, row, "IN_PROGRESS", "Waiting for independent document verification", "P-03")
    release_ready(session, row, ref)
    return row, dict(decision="paused")


def check_onboarded(session, row, ref):
    """A pending purchase first enters the active P-05 window on vendor approval."""
    # Capacity may have changed while this vendor was blocked.
    allocation.enforce(session, row)
    events, effects = traps.split(session, row, ref)
    if not events:
        return
    traps.persist(session, row, events)
    reopen_for_split(session, row, row.id)
    row.linked_request_ids = list(effects.linked_request_ids)
    row.combined_amount = effects.combined_amount
    _apply_policy(session, row, ref)
    refresh_peers(session, row, ref)


def refresh_peers(session, trigger, ref):
    """Recompute each peer's own inclusive window without summing stored aggregates."""
    for rid in trigger.linked_request_ids or []:
        peer = get_request(session, rid)
        if peer.intent != "purchase" or peer.status not in ref.rules["P-05"]["active_statuses"]:
            continue
        events, effects = traps.split(session, peer, ref)
        if peer.status in {"EXECUTING", "COMPLETED"}:
            for event in events:
                event.update(action="review_only", explanation="Existing PO retained for review (P-05)")
            traps.persist(session, peer, events)
            continue
        if list(effects.linked_request_ids) == peer.linked_request_ids and effects.combined_amount == peer.combined_amount:
            continue
        traps.persist(session, peer, events)
        reopen_for_split(session, peer, trigger.id)
        peer.linked_request_ids = list(effects.linked_request_ids)
        peer.combined_amount = effects.combined_amount
        _apply_policy(session, peer, ref)


def _apply_policy(session, row, ref):
    inp = PolicyInput(amount=row.combined_amount or row.amount, vendor=row.vendor_id or row.vendor_name,
                      purchase_amount=row.amount, aggregated_from=tuple(row.linked_request_ids or ()),
                      department=row.department_id, requester_id=row.requester_id,
                      item=row.item, item_category=row.confirmed_json.get("item_category"), urgent=row.urgent,
                      urgent_reason=row.urgent_reason, as_of=row.request_date, quote_count=row.quotes_received)
    result = evaluate_policy(inp, ref)
    for role, owner in zip(result.approvers, result.proposed_owner_ids):
        traps.self_approval(session, row, _original(role, ref, row), owner, role)
    if result.budget_status == "exception_required":
        traps.self_approval(session, row, _role_id(ref, "Finance Head"),
                            _finance_owner(inp, ref, exception=True), "Budget exception")
    row.policy_result_json = result.model_dump(mode="json")
    _move(session, row, "POLICY_CHECKED", "Evaluated confirmed purchase")
    for event in result.trace:
        audit.write(session, row.id, "system", "policy_evaluated", event.code,
                    {"reason": event.detail, "effect": event.effect, "passed": event.passed})
    decision = result.decision
    if decision == "blocked":
        _move(session, row, "BLOCKED", "blacklisted_vendor", "P-03")
        receipt = tools_client.call(session, row, "notify", {
            "request_id": row.id, "requester_id": row.requester_id,
            "idempotency_key": f"BLOCKED-VENDOR-{row.id}", "purpose": "blocked_vendor_alert",
            "recipient": "Procurement", "message": f"{row.id}: approved-vendor requirement failed"})
        return row, dict(decision=decision, message="Approved-vendor requirement failed",
                         procurement_notification=receipt.status)
    pending = result.vendor_status == "pending_onboarding"
    if decision != "workflow_created" and not pending:
        reason = "vendor_unverified" if result.vendor_status == "unknown" else "human_review_required"
        _move(session, row, "BLOCKED", reason, "P-03" if reason == "vendor_unverified" else "P-09")
    elif not plan(session, row, inp, result, ref):
        _move(session, row, "BLOCKED", "human_review_required", "P-09")
        decision = "paused"
    else:
        if pending:
            _move(session, row, "BLOCKED", "vendor_pending", "P-03")
        else:
            _move(session, row, "IN_PROGRESS", "Policy plan created")
        release_ready(session, row, ref)
    return row, {"decision": decision}