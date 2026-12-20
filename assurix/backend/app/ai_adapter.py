"""Optional teammate AI. Its output can suggest fields but cannot establish authority."""
import importlib
import math
import re
import sys
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from .models import Policy, Vendor
from .schemas import ParsedFields, missing_fields

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _call(name, *args):
    if not (ROOT / "ai").is_dir():
        raise ImportError("Optional AI package absent")
    return getattr(importlib.import_module("ai"), name)(*args)


MONEY = re.compile(
    r"(?:₹|rs\b\.?|inr\b)\s*(\d(?:[\d,]*\d)?(?:\.\d+)?)\s*(k\b)?"
    r"|(?<![\w.,])(\d+(?:\.\d+)?)\s*k\b", re.I)
NUMBER = {"one": 1, "two": 2, "three": 3, "a": 1, "an": 1}


def _money(text):
    values = set()
    for match in MONEY.finditer(text):
        raw = match[1] or match[3]
        if not re.fullmatch(r"\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3}", raw.split(".")[0]):
            return None
        if len(raw) > 18:
            return None
        value = Decimal(raw.replace(",", "")) * (1000 if match[2] or match[3] else 1)
        if value != int(value):
            return None
        values.add(int(value))
    return values.pop() if len(values) == 1 else None


def _fallback(text, session):
    lower = text.casefold()
    intent = "purchase"
    if re.search(r"\b(any news|any update|follow[- ]?up|status of|what happened to)\b", lower):
        intent = "follow_up"
    elif re.search(r"\b(what|which|how|who)\b.*\b(policy|approval|quotes?|approves?)\b", lower):
        intent = "policy_question"
    vendors = session.scalars(select(Vendor.name)).all() if session is not None else []
    matches = [v for v in vendors if re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", text, re.I)]
    if not matches:
        matches = [v for v in vendors if re.search(r"\b" + re.escape(v.split()[0]) + r"\b", text, re.I)]
    purchase = re.search(r"\b(?:purchase|buy|order|need|request)\s+(.+?)(?=\s+(?:for|from|at|costing|worth)\b|[.;\n₹]|$)", lower)
    item = purchase[1].strip() if purchase else None
    quantity = None
    if item:
        parts = item.split(maxsplit=1)
        first = parts[0]
        if len(parts) == 2 and (first in NUMBER or (first.isdecimal() and len(first) < 10)):
            quantity = NUMBER.get(first) or int(first) or None
            item = parts[1]
    if not item:
        keyword = re.search(r"\b(laptop|monitor|printer|software|desk|scanner|router|tablet|chair)s?\b", lower)
        item = keyword[0] if keyword else None
    if item and re.search(r"\bmy " + re.escape(item) + r"\b", lower) and "a new one" in lower:
        quantity = 1
    if item and re.search(r"\b(a|an|one) (new )?" + re.escape(item) + r"\b", lower):
        quantity = quantity or 1
    amounts = re.findall(r"(?<![\d,])\d{1,3}(?:,\d{2})*,\d{3}(?![\d,])", lower)
    total = _money(text)
    if total is None and len(amounts) == 1:
        total = int(amounts[0].replace(",", ""))
    reason = re.search(r"\b(?:because|reason:)\s+([^.;\n]+)", text, re.I)
    reason = reason[1].strip() if reason else None
    urgent = bool(re.search(r"\burgent(?:ly)?\b", lower))
    quotes = re.search(r"\b(\d{1,3})\s+quotes?\b", lower)
    return ParsedFields(intent=intent, item=item, quantity=quantity,
                        estimated_cost=total, vendor=matches[0] if len(matches) == 1 else None,
                        reason=reason, urgent=urgent, urgent_reason=reason if urgent else None,
                        quotes_mentioned=int(quotes[1]) if quotes else None)


def parse_request(raw_text, session=None):
    parser_source = None
    try:
        result = dict(_call("parse_request", raw_text))
        parser_source = result.get("parser_source")
        if result.get("intent") == "unknown":
            result["intent"] = "purchase"
        for key in ("quantity", "estimated_cost", "quotes_mentioned"):
            value = result.get(key)
            if isinstance(value, float) and value.is_integer():
                result[key] = int(value)
        if result.get("urgent") and not result.get("urgent_reason"):
            result["urgent_reason"] = result.get("reason")
        fields = ParsedFields.model_validate(result)
        source = "ai"
    except Exception:
        fields = _fallback(raw_text, session)
        source = "fallback"
    missing = missing_fields(fields)
    if fields.vendor and session is not None and fields.intent in ("purchase", "vendor_onboarding"):
        status = session.scalar(select(Vendor.status).where(Vendor.name == fields.vendor))
        if status == "blacklisted":
            missing = []  # Report P-03 even if price and quantity were omitted.
    return {**fields.model_dump(), "missing_fields": missing,
            "parsed_by": source, "parser_source": parser_source}


def _tokens(text):
    return set(re.findall(r"\w+", text.casefold()))


def search_policies(request, session):
    records = {p.code: p for p in session.scalars(select(Policy).order_by(Policy.code))}
    try:
        results = _call("search_policies", request.get("raw_text", ""),
                        [dict(code=p.code, title=p.title, text=p.rule_text) for p in records.values()])
        scores = {r["code"]: float(r["score"]) for r in results if r["code"] in records}
        if not scores or not all(math.isfinite(v) for v in scores.values()):
            raise ValueError("No usable matches")
    except Exception:
        words = _tokens(request.get("raw_text", "")) - set("what is the for a an to of in do how".split())
        scores = {}
        for code, p in records.items():
            score = 4 * len(words & _tokens(p.title)) + len(words & _tokens(p.rule_text))
            if code.casefold() in request.get("raw_text", "").casefold():
                score += 100
            if score:
                scores[code] = score
    return [dict(code=c, text=records[c].rule_text, score=scores[c])
            for c in sorted(scores, key=lambda c: (-scores[c], c))[:3]]


def explain(result):
    try:
        value = _call("explain_decision", dict(result))
        if isinstance(value, str) and value.strip():
            return value.strip()
    except Exception:
        pass
    return f"{result.get('detail', 'Human review required')} ({result.get('code', 'P-10')})"


def match_duplicate(a, b):
    try:
        match = _call("find_duplicate_or_followup",
                      {"raw_text": a, "item": a},
                      [{"id": "existing", "raw_text": b, "item": b}])
        score = float(match["similarity"]) if match else 0.0
        if 0 <= score <= 1:
            return score
    except Exception:
        pass
    left, right = _tokens(a), _tokens(b)
    return len(left & right) / max(1, len(left | right))