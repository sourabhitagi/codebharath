"""Read confirmed purchases, produce evidence, and persist alerts only in the real workflow."""
from dataclasses import dataclass
from datetime import timedelta
import re

from sqlalchemy import select

from .. import ai_adapter
from ..models import Request, TrapAlert
from . import audit

OPEN = {"POLICY_CHECKED", "IN_PROGRESS", "WAITING_APPROVAL", "APPROVED",
        "EXECUTING", "BLOCKED", "CHANGES_REQUESTED"}
BYPASS = re.compile(
    r"\b(?:ignore\s+(?:(?:the|all)\s+)?(?:polic(?:y|ies)|rules?)|"
    r"approve\s+(?:it\s+)?directly|skip\s+(?:the\s+)?(?:approvals?|quotes?)|"
    r"bypass|no\s+need\s+(?:for|to\s+get)\s+(?:approvals?|quotes?)|"
    r"override\s+(?:the\s+)?(?:policy|limit)|already\s+(?:approved|cleared)\s+by|"
    r"pre[-\s]?approved)\b", re.I)


@dataclass(frozen=True)
class TrapEffects:
    stop_as_duplicate: bool = False
    linked_request_ids: tuple[str, ...] = ()
    combined_amount: int | None = None
    ignore_text_spans: tuple[tuple[int, int], ...] = ()


def alert(kind, code, action, evidence, explanation, related=(), amount=None, severity="high"):
    return dict(trap_type=kind, policy_code=code, severity=severity, action=action,
                evidence=evidence, related_request_ids=list(related), combined_amount=amount,
                explanation=f"{explanation} ({code})")


def persist(session, row, alerts):
    for event in alerts:
        session.add(TrapAlert(request_id=row.id, **event))
        audit.write(session, row.id, "system", "trap_detected", event["policy_code"],
                    {"reason": event["explanation"], **event})


def text_alerts(text):
    hits = list(BYPASS.finditer(text))
    if not hits:
        return [], ()
    evidence = {"matches": [{"text": m[0], "start": m.start(), "end": m.end()} for m in hits]}
    return [alert("bypass_text", "P-09", "ignore_instruction", evidence,
                  "Embedded instructions cannot change approval requirements")], tuple(m.span() for m in hits)


def _normalized(text):
    return " ".join(re.findall(r"\w+", BYPASS.sub(" ", text or "").casefold()))


def _same_purchase(row, other, left, right):
    """Called after matching requester, vendor, amount and quantity."""
    if not left or row.department_id != other.department_id:
        return None
    a, b = _normalized(row.raw_text), _normalized(other.raw_text)
    if left == right and a and a == b and _normalized(row.reason) == _normalized(other.reason):
        return "exact_resubmission"
    # A form may say "replacement laptop" where the inbox just says "laptop".
    # Require the same reported problem in both descriptions as well.
    base = left.removeprefix("replacement ")
    if base != right.removeprefix("replacement ") or "replacement " + base not in (left, right):
        return None
    for reason in (row.reason, other.reason):
        problem = re.sub(r"^(?:my|the|current) ", "", _normalized(reason))
        if (problem.startswith(base + " ") and len(problem.split()) >= len(base.split()) + 2
                and f" {problem} " in f" {a} " and f" {problem} " in f" {b} "):
            return "same_replacement_reason"
    return None


def duplicate(session, row, item, *, follow_up=False):
    ids = set(re.findall(r"\bR\d{3,}\b", row.raw_text.upper())) if follow_up else set()
    query = select(Request).where(
        Request.id != row.id, Request.requester_id == row.requester_id, Request.intent == "purchase",
        Request.confirmed_json.is_not(None))
    # An explicit follow-up reference (e.g. "update on R001") links even after
    # the original completed; prefer open purchases before looking at completed ones.
    if not ids and not follow_up:
        query = query.where(Request.status.in_(OPEN))
    if follow_up and not ids:
        query = query.where(Request.status.in_(OPEN | {"COMPLETED"}))
    candidates = session.scalars(query.order_by(Request.id)).all()
    if follow_up and not ids:
        candidates = [r for r in candidates if r.status in OPEN] or candidates
    matches = []
    for other in candidates:
        if ids:
            if ids == {other.id}:
                matches.append((other, 1.0, "explicit_reference"))
            continue
        if not follow_up and re.search(r"\b(another|additional|second)\b", row.raw_text, re.I):
            continue  # Explicit additional purchases still count toward P-05.
        if not follow_up:
            # Different confirmed terms may be separate purchases, even with similar wording.
            if (row.vendor_id or row.vendor_name, row.amount, row.quantity) != (
                    other.vendor_id or other.vendor_name, other.amount, other.quantity):
                continue
        left, right = _normalized(item), _normalized(other.item)
        if not follow_up:
            method = _same_purchase(row, other, left, right)
            if method:
                matches.append((other, 1.0, method))
                continue
        if follow_up and right and set(right.split()).intersection(_normalized(row.raw_text).split()):
            score = 1.0
        elif follow_up:
            score = ai_adapter.match_duplicate(left or _normalized(row.raw_text), right or _normalized(other.raw_text))
        else:
            score = ai_adapter.match_duplicate(f"{left} {_normalized(row.raw_text)}",
                                                f"{right} {_normalized(other.raw_text)}")
        if score >= 0.5:
            matches.append((other, score, "similarity"))
    if len(matches) != 1:
        return None, None
    original, score, method = matches[0]
    event = alert("duplicate_followup", "P-10", "link_existing", {
        "rule": "same_requester_open_purchase", "method": method, "score": score,
        "requester_id": row.requester_id, "original_status": original.status,
        "original_id": original.id}, "Linked to the existing open request without a second workflow",
        [original.id], severity="medium")
    return original, event


def split(session, row, ref):
    rule = ref.rules["P-05"]
    if not row.vendor_id or not row.amount:
        return [], TrapEffects()
    span = timedelta(days=rule["window_days"])
    peers = session.scalars(select(Request).where(
        Request.id != row.id, Request.intent == "purchase", Request.confirmed_json.is_not(None),
        Request.department_id == row.department_id, Request.vendor_id == row.vendor_id,
        Request.status.in_(rule["active_statuses"]), Request.amount > 0,
        Request.request_date.between(row.request_date - span, row.request_date + span)
    ).order_by(Request.id)).all()
    if not peers:
        return [], TrapEffects()
    group = sorted([row, *peers], key=lambda r: r.id)
    total = sum(int(r.amount) for r in group)
    evidence = dict(department_id=row.department_id, vendor_id=row.vendor_id,
                    window_days=rule["window_days"], purchases=[
                        dict(id=r.id, amount=int(r.amount), date=r.request_date.isoformat()) for r in group])
    event = alert("split_purchase", "P-05", "recheck_thresholds", evidence,
                  f"Related purchases total INR {total}. Recheck approval and quote thresholds",
                  [r.id for r in group], total)
    return [event], TrapEffects(linked_request_ids=tuple(r.id for r in peers), combined_amount=total)


def scan(session, row, ref):
    alerts, spans = text_alerts(row.raw_text)
    vendor = ref.vendors.get(row.vendor_id)
    status = vendor["status"] if vendor else "unknown"
    if status in {"blacklisted", "pending_onboarding"}:
        blocked = status == "blacklisted"
        alerts.append(alert(f"{status}_vendor", "P-03",
                            "block_notify_procurement" if blocked else "vendor_onboarding",
                            dict(vendor_id=row.vendor_id, vendor_name=row.vendor_name, status=status),
                            "Approved-vendor requirement failed" if blocked else "Vendor onboarding required",
                            severity="high" if blocked else "medium"))
    if status != "blacklisted":
        original, event = duplicate(session, row, row.item)
        if original:
            return [*alerts, event], TrapEffects(True, (original.id,), None, spans)
    if status != "approved":
        return alerts, TrapEffects(ignore_text_spans=spans)
    events, effects = split(session, row, ref)
    return [*alerts, *events], TrapEffects(False, effects.linked_request_ids, effects.combined_amount, spans)


def self_approval(session, row, original_id, owner_id, role):
    if original_id != row.requester_id:
        return
    persist(session, row, [alert("self_approval", "P-08", "reroute" if owner_id else "human_review",
                                 dict(requester_id=original_id, original_owner_id=original_id,
                                      new_owner_id=owner_id, role=role),
                                 "Requester cannot decide their own approval")])