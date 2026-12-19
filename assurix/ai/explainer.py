"""Deterministic, template-first explanations citing the policy code.

The explainer only words a decision the rule engine already made. It never
changes facts and never grants an approval. When the backend does not pass
approver/quote facts, they are derived deterministically from the amount
using the P-01/P-02 thresholds, so explanations are never vague.
"""
from typing import Dict, Optional

_TEMPLATES = {
    "P-01": "Approval route set by P-01 (approval matrix) for amount {amount}: {approvers}. "
            "Approvals happen in this order, and the PO can be released only after all of them.",
    "P-02": "P-02 (quotes) requires {quotes_required} written quote(s) at this amount; "
            "{quotes_mentioned} mentioned so far.",
    "P-03": "P-03 (vendors): vendor {vendor} has status {vendor_status}. Only approved vendors "
            "may be used; blacklisted vendors are rejected and Procurement is notified, and "
            "pending vendors wait until onboarding completes.",
    "P-04": "P-04 (budget): this purchase is checked against the department's remaining budget "
            "of {remaining_budget}. Exceeding it needs a written Finance Head exception.",
    "P-05": "P-05 (no splitting): related purchases from the same vendor by the same department "
            "within 7 days are added together ({aggregated_amount}) before limits are checked, "
            "so splitting cannot bypass an approval limit.",
    "P-06": "P-06 (response times): each approval step gets {sla_days} working day(s); a reminder "
            "goes on day 2 and it escalates to the approver's manager on day 3.",
    "P-07": "P-07 (leave): the approver is on leave, so this step routes to {delegate}.",
    "P-08": "P-08 (separation of duties): nobody approves their own request, so this step is "
            "rerouted to {rerouted_to}.",
    "P-09": "P-09 (human authorisation): a named human must confirm this step. The software "
            "prepares, routes, reminds and records; it cannot approve money itself.",
    "P-10": "P-10 (records): this decision is recorded with who acted, when, the policy applied "
            "and the reason.",
}


def _fmt(value) -> str:
    if value is None:
        return "not stated"
    if isinstance(value, (int, float)):
        return "₹{:,}".format(value)
    return str(value)


def approvers_for_amount(amount) -> Optional[str]:
    """P-01 approval chain for an amount (deterministic policy fact)."""
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return None
    if value <= 25_000:
        return "Line Manager"
    if value <= 100_000:
        return "Department Head"
    if value <= 500_000:
        return "Department Head, then Finance Head"
    return "Department Head, then Finance Head, then Director"


def quotes_required_for_amount(amount) -> Optional[int]:
    """P-02 quote requirement for an amount (deterministic policy fact)."""
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return None
    if value > 200_000:
        return 3
    if value > 50_000:
        return 2
    return 0


def explain_policy(policy_code, facts=None) -> str:
    """One plain-language sentence-set for a policy, filled with given facts."""
    facts = facts or {}
    code = str(policy_code or "").upper()
    if code and not code.startswith("P-"):
        digits = "".join(ch for ch in code if ch.isdigit())
        code = "P-" + digits.zfill(2) if digits else code
    template = _TEMPLATES.get(code)
    if not template:
        return f"{code or 'Policy'}: no template explanation available; see the policy text."
    amount = facts.get("amount", facts.get("estimated_cost"))
    values = {
        "amount": _fmt(amount),
        "approvers": facts.get("approvers")
        or approvers_for_amount(amount)
        or "the approver required by the matrix",
        "quotes_required": facts.get("quotes_required")
        if facts.get("quotes_required") is not None
        else (quotes_required_for_amount(amount)
              if quotes_required_for_amount(amount) is not None
              else "the required number of"),
        "quotes_mentioned": facts.get("quotes_mentioned", 0),
        "vendor": facts.get("vendor") or "the named vendor",
        "vendor_status": facts.get("vendor_status")
        or "checked against the vendor list",
        "remaining_budget": _fmt(facts.get("remaining_budget")),
        "aggregated_amount": _fmt(facts.get("aggregated_amount")),
        "sla_days": facts.get("sla_days", 2),
        "delegate": facts.get("delegate")
        or "the named delegate (or the approver's manager)",
        "rerouted_to": facts.get("rerouted_to") or "the requester's manager",
    }
    return template.format(**values)


def explain_decision(decision, policy_codes=None, facts=None) -> str:
    """Explain a backend decision: headline + one line per policy code."""
    facts = facts or {}
    codes = policy_codes or facts.get("policy_codes") or []
    headline = {
        "workflow_created": "Workflow created. ",
        "blocked": "Request blocked. ",
        "rejected": "Request rejected. ",
        "needs_information": "More information is needed before this can proceed. ",
        "policy_answer": "Policy answer. ",
        "follow_up_linked": "Linked to the original request. ",
    }.get(str(decision), "")
    lines = [explain_policy(code, facts) for code in codes]
    return (headline + " ".join(lines)).strip() or \
        "No policy explanation available for this decision."
