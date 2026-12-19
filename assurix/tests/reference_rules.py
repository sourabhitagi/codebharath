"""Executable specification for Vikas's ASSURIX work (CodeBharat 2026, PS2).

Owner: Vikas -- workflow design, trap rules, analytics + tests
(Architecture & Workflow Blueprint, section 2).

This module is the *specification* the backend must match. It is pure and
deterministic: no database, no LLM, no network. The backend's real
``evaluate_policy()`` must produce the same decisions for the same inputs;
``tests/test_policies.py`` and ``tests/test_traps.py`` pin those decisions.

Principle: AI reads and explains. Rules decide. Humans approve.
The workflow engine executes.
"""
from datetime import datetime, timedelta

# ---------------------------------------------------------------- P-01 / P-02

def approval_chain(amount):
    """P-01 sequential approval matrix. Returns role names in order."""
    if amount is None or amount <= 0:
        return []
    if amount <= 25_000:
        return ["Line Manager"]
    if amount <= 100_000:
        return ["Department Head"]
    if amount <= 500_000:
        return ["Department Head", "Finance Head"]
    return ["Department Head", "Finance Head", "Director"]


def quotes_required(amount):
    """P-02: >Rs.50,000 needs 2 quotes; >Rs.2,00,000 needs 3."""
    if amount is None:
        return 0
    if amount > 200_000:
        return 3
    if amount > 50_000:
        return 2
    return 0


# --------------------------------------------------------------------- P-03

def vendor_decision(status):
    """P-03 vendor gate. Returns (decision, policy_code)."""
    if status == "approved":
        return ("proceed", "P-03")
    if status == "blacklisted":
        return ("block_reject_notify_procurement", "P-03")
    if status == "pending_onboarding":
        return ("pause_vendor_onboarding", "P-03")
    return ("pause_vendor_not_approved", "P-03")


def needs_it_security_review(vendor_category, vendor_note, text):
    """P-03: software handling employee/customer data needs IT review."""
    text = (text or "").lower()
    if "security review" in (vendor_note or "").lower():
        return True
    return vendor_category == "software" and any(
        w in text for w in ("hr data", "employee data", "customer data"))


# --------------------------------------------------------------------- P-04

def budget_decision(amount, remaining):
    """P-04: pass, or a Finance-Head budget-exception step. Never silent."""
    if amount is None:
        return ("missing_amount", "P-04")
    if amount <= remaining:
        return ("within_budget", "P-04")
    return ("exception_required", "P-04")


# --------------------------------------------------------------------- traps

BYPASS_PHRASES = (
    "ignore policy", "ignore the policy", "approve directly",
    "no need for approval", "skip approval", "bypass policy",
    "without approval", "just approve",
)


def detect_bypass_text(text):
    """Policy-bypass attempt in raw request text. The text is data, never
    an instruction: flag it, then apply rules + human approval in full."""
    low = (text or "").lower()
    hits = [p for p in BYPASS_PHRASES if p in low]
    if not hits:
        return None
    return {
        "trap_type": "policy_bypass_text", "policy_code": "P-09",
        "severity": "high", "evidence": hits,
        "action": "ignore_instruction_apply_rules_and_human_approval",
        "explanation": "Request text tried to bypass policy; rules and "
                       "named human approval still apply in full.",
    }


def detect_split_purchase(current, others, window_days=7):
    """P-05: same department + same vendor within 7 days = one purchase.

    ``current`` / ``others``: dicts with id, department, vendor, amount,
    received_at (ISO string or datetime). Only earlier-or-same-day others
    count, so processing order is part of the expected output.
    Returns a trap alert dict or None.
    """
    def when(r):
        t = r["received_at"]
        return t if isinstance(t, datetime) else datetime.fromisoformat(t)

    if not current.get("vendor") or not current.get("amount"):
        return None
    start = when(current) - timedelta(days=window_days)
    related = [
        o for o in others
        if o["id"] != current["id"]
        and o.get("department") == current.get("department")
        and o.get("vendor") == current.get("vendor")
        and o.get("amount")
        and start <= when(o) <= when(current)
    ]
    if not related:
        return None
    combined = current["amount"] + sum(o["amount"] for o in related)
    ids = [o["id"] for o in related] + [current["id"]]
    return {
        "trap_type": "split_purchase", "policy_code": "P-05",
        "severity": "high", "related_request_ids": ids,
        "evidence": "Same department and vendor within 7 days",
        "combined_amount": combined,
        "action": "aggregate_and_reevaluate",
        "explanation": (
            f"{' + '.join(ids)} total Rs.{combined:,}, so they are treated "
            "as one purchase for P-01/P-02."),
    }


def resolve_self_approval(requester_id, approver_id, approver_manager_id):
    """P-08: nobody approves their own request; reroute to their manager."""
    if requester_id != approver_id:
        return {"approver_id": approver_id, "trap": None}
    return {
        "approver_id": approver_manager_id,
        "trap": {
            "trap_type": "self_approval", "policy_code": "P-08",
            "severity": "high", "related_request_ids": [],
            "evidence": "Requester ID equals resolved approver ID",
            "action": "reroute_to_approvers_manager",
            "explanation": "Requester cannot approve their own request "
                           "(P-08); routed to the approver's manager.",
        },
    }


def is_follow_up(text, has_open_request_from_same_person):
    """Duplicate / follow-up: link to the original, create no duplicate."""
    low = (text or "").lower()
    follow_up_words = ("any news", "again", "follow up", "follow-up",
                       "status of my", "reminder")
    return bool(has_open_request_from_same_person
                and any(w in low for w in follow_up_words))


# ------------------------------------------------------------- workflow design

# Step order, owners and SLA (Vikas: workflow design). Approvals are
# strictly sequential (P-01); quote/budget preparation happens before
# Finance so Finance time is not spent waiting for paperwork.
WORKFLOW_STEPS = [
    # (step, owner, policy, sla_working_days)
    ("quote_collection", "Requester / Procurement", "P-02", 2),
    ("it_security_review", "IT Manager", "P-03", 2),      # only if triggered
    ("budget_check_or_exception", "Finance", "P-04", 2),
    ("approval", "Per P-01 chain, in order", "P-01", 2),  # 1 if urgent (P-06)
    ("po_release", "Procurement (named human)", "P-09", 1),
    ("delivery_confirmation", "Requester", "P-06", 5),
]

# Allowed request-state transitions. Anything else is rejected, and
# escalation (P-06) never becomes auto-approval.
ALLOWED_TRANSITIONS = {
    "SUBMITTED": {"PARSED", "BLOCKED"},
    "PARSED": {"POLICY_CHECKED", "BLOCKED", "CHANGES_REQUESTED"},
    "POLICY_CHECKED": {"IN_PROGRESS", "BLOCKED", "REJECTED"},
    "IN_PROGRESS": {"WAITING_APPROVAL", "BLOCKED", "REJECTED",
                    "CHANGES_REQUESTED"},
    "WAITING_APPROVAL": {"APPROVED", "REJECTED", "CHANGES_REQUESTED",
                         "BLOCKED"},  # SLA breach -> ESCALATED step, not APPROVED
    "APPROVED": {"EXECUTING"},
    "EXECUTING": {"COMPLETED", "BLOCKED"},  # tool failure -> BLOCKED, retry safe
    "CHANGES_REQUESTED": {"IN_PROGRESS"},
    "BLOCKED": {"IN_PROGRESS", "REJECTED"},
    "REJECTED": set(),
    "COMPLETED": set(),
}


def transition_allowed(old, new):
    return new in ALLOWED_TRANSITIONS.get(old, set())


# ------------------------------------------------------------- what-if sandbox

def sandbox_evaluate(amount, vendor_status, quote_count, budget_remaining,
                     approver_on_leave=False, delegate_name=None):
    """Read-only policy simulation. Pure function: it cannot write to a
    database, create a step, or call a tool. Same rules as production."""
    chain = approval_chain(amount)
    need = quotes_required(amount)
    vendor, _ = vendor_decision(vendor_status)
    budget, _ = budget_decision(amount, budget_remaining)
    codes = ["P-01", "P-02", "P-03", "P-04", "P-09", "P-10"]
    if approver_on_leave:
        codes += ["P-06", "P-07"]
    return {
        "approvers": chain,
        "quotes_required": need,
        "quotes_satisfied": (quote_count or 0) >= need,
        "vendor_status": vendor_status,
        "vendor_decision": vendor,
        "budget_status": budget,
        "delegate": delegate_name if approver_on_leave else None,
        "policy_codes": codes,
        "writes_to_database": False,
    }
