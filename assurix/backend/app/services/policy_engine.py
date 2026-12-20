"""Pure policy decisions. No persistence, workflow creation, notifications or approvals."""
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .reference_data import ReferenceData


@dataclass(frozen=True)
class PolicyInput:
    amount: float | Decimal | None
    vendor: str | None
    quote_count: int = 0
    department: str | None = None
    approver_on_leave: bool = False
    requester_id: str | None = None
    item: str | None = None
    item_category: str | None = None
    urgent: bool = False
    urgent_reason: str | None = None
    as_of: date | None = None
    aggregated_from: tuple[str, ...] = ()
    purchase_amount: float | Decimal | None = None


class RuleOutcome(BaseModel):
    model_config = ConfigDict(frozen=True)
    code: str
    passed: bool
    effect: str
    detail: str


class PolicyResult(BaseModel):
    decision: Literal["workflow_created", "blocked", "paused", "missing_information"]
    approvers: list[str] = Field(default_factory=list)
    quotes_required: int = 0
    quotes_missing: int = 0
    vendor_status: str = "unknown"
    budget_status: str = "unknown"
    expected_wait: str | None = None
    expected_wait_hours_total: float | None = None
    policy_codes: list[str]
    security_review_required: bool = False
    blocking_reasons: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    delegate: str | None = None
    proposed_owner_ids: list[str | None] = Field(default_factory=list)
    flag_for_human: bool = False
    trace: list[RuleOutcome]


SENSITIVE = re.compile(
    r"\b(?:software|licen[cs]e|saas|subscription|cloud|hosting|server|database|data|"
    r"analytics|vpn|firewall|antivirus|crm|erp|api|ai\s+tool|plugin|accounts?|credentials?)\b",
    re.I,
)


def _amount(value):
    if isinstance(value, bool) or not isinstance(value, (float, int, Decimal)):
        return None
    number = Decimal(str(value))
    return number if number.is_finite() and number > 0 and number == int(number) else None


def _band(amount, bands):
    return next(b for b in bands if b["max_inclusive"] is None or amount <= b["max_inclusive"])


def rule_p01_approvers(amount, ref):
    roles = _band(amount, ref.rules["P-01"]["approval_bands"])["roles"]
    return roles, RuleOutcome(code="P-01", passed=True, effect="sequential_approval",
                              detail=f"INR {amount}: {' then '.join(roles)}")


def rule_p02_quotes(amount, count, ref):
    required = _band(amount, ref.rules["P-02"]["bands"])["required"]
    return required, RuleOutcome(code="P-02", passed=count >= required,
                                 effect="quotes_met" if count >= required else "collect_quotes",
                                 detail=f"{count} verified, {required} required before approval")


def rule_p03_vendor(inp, vendor, ref):
    status = vendor["status"] if vendor else "unknown"
    action = ref.rules["P-03"]["vendor_actions"].get(status, "procurement_review")
    sensitive = any(SENSITIVE.search(s or "") for s in (
        inp.item, inp.item_category, vendor["category"] if vendor else None))
    detail = f"Vendor {status}"
    if sensitive:
        detail += "; IT Security review required"
    if status == "blacklisted":
        detail += "; approved-vendor requirement failed, notify Procurement"
    return sensitive, RuleOutcome(code="P-03", passed=status == "approved",
                                  effect=action, detail=detail)


def rule_p04_budget(amount, department):
    remaining = department["budget_remaining"] if department else None
    if remaining is None or amount is None:
        return RuleOutcome(code="P-04", passed=False, effect="unknown",
                           detail="Department budget or purchase amount unavailable")
    ok = amount <= remaining
    return RuleOutcome(code="P-04", passed=ok,
                       effect="within_budget" if ok else "exception_required",
                       detail=f"INR {amount} purchase against INR {remaining} remaining")


def rule_p05_aggregate(inp):
    return RuleOutcome(code="P-05", passed=True, effect="aggregate_thresholds",
                       detail=f"INR {inp.amount} including {', '.join(inp.aggregated_from)}")


def rule_p06_urgent(inp, ref):
    valid = not ref.rules["P-06"]["urgent_reason_required"] or bool((inp.urgent_reason or "").strip())
    return RuleOutcome(code="P-06", passed=valid, effect="urgency_review",
                       detail="Reason supplied" if valid else "Urgent requests require a reason")


def approval_deadlines(ready_at: datetime, ref: ReferenceData, urgent=False):
    from .. import config
    if config.DEMO_APPROVAL_SECONDS > 0:
        return (ready_at + timedelta(seconds=config.DEMO_APPROVAL_SECONDS / 2),
                ready_at + timedelta(seconds=config.DEMO_APPROVAL_SECONDS))
    rule = ref.rules["P-06"]
    from ..meridian import working_day
    days = rule["urgent_working_days" if urgent else "working_days"]
    reminder = working_day(ready_at, 1) if days > 1 else ready_at
    return reminder, working_day(ready_at, days)


def _base_owner(role, requester, department, ref):
    if role == "Line Manager":
        return requester["manager_id"] if requester else None
    if role == "Department Head":
        return department["head_id"] if department else None
    matches = [u["id"] for u in ref.users.values() if u["role"] == role]
    return matches[0] if len(matches) == 1 else None


def _absent(user, day):
    return bool(user and user["leave_start"] and user["leave_end"]
                and user["leave_start"] <= day <= user["leave_end"])


def rule_p07_delegate(owner, role, day, inp, ref):
    scope = {"Line Manager": "line_manager_approval", "Department Head": "department_approval",
             "Finance Head": "finance_approval"}.get(role)
    candidate = ref.users.get(owner["delegate_id"]) if owner else None
    valid = bool(candidate and candidate["id"] not in (inp.requester_id, owner["id"])
                 and not _absent(candidate, day) and any(
                     g["approver_id"] == owner["id"] and g["delegate_id"] == candidate["id"]
                     and g["scope"] in (scope, "leave_approval") and g["valid_from"] <= day <= g["valid_to"]
                     for g in ref.delegations))
    name = candidate["name"] if valid else "named delegate required"
    if not valid and owner and _absent(owner, day):
        manager = ref.users.get(owner["manager_id"])
        if manager and manager["id"] not in (inp.requester_id, owner["id"]) and not _absent(manager, day):
            return manager, None, RuleOutcome(
                code="P-07", passed=True, effect="manager_review",
                detail=f"{role}: no active delegate. Human review by {manager['id']} required")
    return candidate if valid else None, name, RuleOutcome(
        code="P-07", passed=valid, effect="delegate" if valid else "human_review",
        detail=f"{role}: {name}")


def rule_p08_self(owner, ref):
    alternate = ref.users.get(owner["manager_id"])
    if alternate == owner:
        alternate = None
    return alternate, RuleOutcome(code="P-08", passed=bool(alternate), effect="prevent_self_approval",
                                  detail=f"{owner['id']} -> {alternate['id'] if alternate else 'human review'}")


def _routing(inp, roles, requester, department, ref, trace):
    day = inp.as_of or ref.as_of
    ids, delegate = [], None
    for index, role in enumerate(roles):
        owner = ref.users.get(_base_owner(role, requester, department, ref))
        if owner and owner["id"] == inp.requester_id:
            owner, event = rule_p08_self(owner, ref)
            trace.append(event)
        if (index == 0 and inp.approver_on_leave) or _absent(owner, day):
            owner, name, event = rule_p07_delegate(owner, role, day, inp, ref)
            delegate = delegate or name
            trace.append(event)
        ids.append(owner["id"] if owner else None)
    return ids, delegate


def _wait(roles, ref):
    if not roles or any(role not in ref.medians for role in roles):
        return None, None
    slowest = max(roles, key=ref.medians.get)
    label = "Finance" if slowest == "Finance Head" else slowest
    return (f"{label} median {ref.medians[slowest]:.1f}h",
            round(sum(ref.medians[role] for role in roles), 6))


def lookup_reference(index, value):
    key = (value or "").strip()
    return index.get(key) or index.get(key.casefold())


def evaluate_policy(inp: PolicyInput, ref: ReferenceData) -> PolicyResult:
    amount = _amount(inp.amount)
    purchase = _amount(inp.purchase_amount) if inp.aggregated_from else amount
    department = lookup_reference(ref.departments, inp.department)
    vendor = lookup_reference(ref.vendors, inp.vendor)
    requester = ref.users.get(inp.requester_id)
    missing, trace, reasons = [], [], []
    if amount is None:
        missing.append("amount")
    if inp.aggregated_from and (purchase is None or (amount and purchase > amount)):
        missing.append("purchase_amount")
    if type(inp.quote_count) is not int or inp.quote_count < 0:
        missing.append("quote_count")
    if not (inp.vendor or "").strip():
        missing.append("vendor")
    if inp.requester_id is not None and not requester:
        missing.append("requester_id")
    if not department or (requester and requester["department_id"] != department["id"]):
        missing.append("department")
        department = None
    elif department["budget_remaining"] is None:
        missing.append("budget_remaining")
    if inp.urgent:
        urgent = rule_p06_urgent(inp, ref)
        trace.append(urgent)
        if not urgent.passed:
            missing.append("urgent_reason")

    sensitive, check = rule_p03_vendor(inp, vendor, ref)
    trace.append(check)
    status = vendor["status"] if vendor else "unknown"
    roles, required, ids, delegate = (), 0, [], None
    budget_status = "unknown"
    if status == "blacklisted":
        decision = "blocked"
        reasons.append(check.detail)
    elif missing:
        decision = "missing_information"
        reasons.append("Missing or invalid: " + ", ".join(missing))
    elif status != "approved":
        decision = "paused"
        reasons.append("Vendor onboarding required" if status == "pending_onboarding" else "Procurement review required")
    else:
        roles, approval = rule_p01_approvers(amount, ref)
        required, quotes = rule_p02_quotes(amount, inp.quote_count, ref)
        budget = rule_p04_budget(purchase, department)
        budget_status = budget.effect
        trace.extend([approval, quotes, budget])
        if inp.aggregated_from:
            trace.append(rule_p05_aggregate(inp))
        if not quotes.passed:
            reasons.append(quotes.detail)
        if not budget.passed:
            reasons.append("Finance Head budget exception approval required")
        if sensitive:
            reasons.append("IT Security review required")
        ids, delegate = _routing(inp, roles, requester, department, ref, trace)
        unresolved = (requester is not None and None in ids) or any(
            not event.passed and event.code in ("P-07", "P-08") for event in trace)
        decision = "paused" if unresolved else "workflow_created"
        if unresolved:
            reasons.append("Named approver requires human resolution")
        trace.append(RuleOutcome(code="P-09", passed=not unresolved, effect="human_approval_required",
                                 detail="Every consequential action requires named human approval"))
    if not department and inp.approver_on_leave:
        delegate = "named delegate required"
    trace.append(RuleOutcome(code="P-10", passed=not missing, effect="audit_required",
                             detail="Record decision and evidence in the real workflow"))
    trace.sort(key=lambda event: event.code)
    wait, total = _wait(roles, ref)
    return PolicyResult(
        decision=decision, approvers=list(roles), quotes_required=required,
        quotes_missing=max(0, required - inp.quote_count) if required else 0,
        vendor_status=status, budget_status=budget_status, security_review_required=sensitive,
        expected_wait=wait, expected_wait_hours_total=total, proposed_owner_ids=ids,
        flag_for_human=any(e.effect in ("manager_review", "human_review") or
                           (e.code == "P-08" and not e.passed) for e in trace),
        policy_codes=sorted({event.code for event in trace}), trace=trace, delegate=delegate,
        blocking_reasons=reasons, missing_fields=missing,
    )