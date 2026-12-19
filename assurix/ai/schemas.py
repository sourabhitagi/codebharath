"""Shared result schema for ASSURIX AI intake.

The backend imports plain dicts, so every parser (LLM or fallback) returns
exactly these keys. Money is INR. Unknown values stay None and are named in
``missing_fields``; the AI never invents an amount, vendor or approval.

Additive fields (backward compatible): ``field_confidence`` maps field ->
0..1 confidence, ``amount_basis`` says how estimated_cost was derived
("stated_total", "unit_price_x_quantity", "quoted_amount", ...), and
``warnings`` lists things a human should double-check.
"""
from typing import Any, Dict, List, Optional

INTENTS = {"purchase", "policy_question", "follow_up", "vendor_onboarding", "unknown"}

FIELDS = (
    "intent", "item", "quantity", "unit_price", "estimated_cost", "vendor",
    "reason", "urgent", "urgency", "deadline", "quotes_mentioned",
    "quotes_attached", "missing_fields", "confidence", "parser_source",
    "field_confidence", "amount_basis", "warnings",
)


def empty_result(parser_source: str = "fallback") -> Dict[str, Any]:
    return {
        "intent": "unknown",
        "item": None,
        "quantity": None,
        "unit_price": None,
        "estimated_cost": None,
        "vendor": None,
        "reason": None,
        "urgent": False,
        "urgency": "normal",
        "deadline": None,
        "quotes_mentioned": None,
        "quotes_attached": False,
        "missing_fields": [],
        "confidence": 0.0,
        "parser_source": parser_source,
        "field_confidence": {},
        "amount_basis": None,
        "warnings": [],
    }


def _positive_number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    try:
        text = str(value).replace(",", "").replace("₹", "").strip()
        for token in ("Rs.", "Rs", "INR", "inr"):
            text = text.replace(token, "")
        number = float(text.strip())
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return int(number) if number.is_integer() else number


def _clamp01(value: Any) -> float:
    try:
        return round(max(0.0, min(1.0, float(value))), 3)
    except (TypeError, ValueError):
        return 0.0


def normalize_result(raw: Any, parser_source: str) -> Dict[str, Any]:
    """Sanitize parser/LLM output into the canonical schema."""
    result = empty_result(parser_source)
    if not isinstance(raw, dict):
        result["missing_fields"] = compute_missing_fields(result)
        return result
    intent = str(raw.get("intent") or "unknown").strip().lower()
    result["intent"] = intent if intent in INTENTS else "unknown"
    for key in ("item", "vendor", "reason", "deadline"):
        value = raw.get(key)
        result[key] = str(value).strip()[:200] if value not in (None, "") else None
    quantity = _positive_number(raw.get("quantity"))
    result["quantity"] = int(quantity) if quantity else None
    result["unit_price"] = _positive_number(raw.get("unit_price"))
    result["estimated_cost"] = _positive_number(raw.get("estimated_cost"))
    if result["estimated_cost"] is None and result["quantity"] and result["unit_price"]:
        result["estimated_cost"] = result["quantity"] * result["unit_price"]
        result["amount_basis"] = "unit_price_x_quantity"
    if raw.get("amount_basis"):
        result["amount_basis"] = str(raw["amount_basis"])[:60]
    elif result["estimated_cost"] is not None and result["amount_basis"] is None:
        result["amount_basis"] = "stated_amount"
    urgent = raw.get("urgent")
    if urgent is None:
        urgent = str(raw.get("urgency") or "").lower() == "urgent"
    result["urgent"] = bool(urgent)
    result["urgency"] = "urgent" if result["urgent"] else "normal"
    quotes = _positive_number(raw.get("quotes_mentioned"))
    result["quotes_mentioned"] = int(quotes) if quotes is not None else (
        0 if raw.get("quotes_mentioned") == 0 else None
    )
    result["quotes_attached"] = bool(raw.get("quotes_attached")) or bool(
        result["quotes_mentioned"])
    result["confidence"] = _clamp01(raw.get("confidence"))
    field_confidence = raw.get("field_confidence")
    if isinstance(field_confidence, dict):
        result["field_confidence"] = {
            str(k): _clamp01(v) for k, v in field_confidence.items()
            if k in FIELDS
        }
    warnings = raw.get("warnings")
    if isinstance(warnings, list):
        result["warnings"] = [str(w)[:160] for w in warnings[:6]]
    result["missing_fields"] = compute_missing_fields(result)
    return result


def compute_missing_fields(result: Dict[str, Any]) -> List[str]:
    missing = []
    intent = result.get("intent")
    if intent == "purchase":
        if not result.get("item"):
            missing.append("item")
        if result.get("estimated_cost") is None:
            missing.append("estimated_cost")
        if not result.get("vendor"):
            missing.append("vendor")
    elif intent == "vendor_onboarding":
        if not result.get("vendor"):
            missing.append("vendor")
    elif intent == "unknown":
        missing.append("intent")
    return missing
