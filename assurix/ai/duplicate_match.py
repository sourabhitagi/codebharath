"""Duplicate / follow-up matching across requests.

Returns similarity evidence only. Whether a match is a duplicate, a split
purchase (P-05) or a harmless repeat is decided by backend trap rules.

Scoring combines entity evidence (requester, item, vendor, amount,
department), token Jaccard similarity over subject/body, and date
proximity. Wording like "another / second / additional" marks a deliberate
repeat: it returns related evidence (useful for P-05) but is never labelled
a possible duplicate.
"""
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

_FOLLOW_UP_RE = re.compile(
    r"\b(any (news|update)|status|follow(ing)?[ -]?up|me again|"
    r"same .* again|what happened|still waiting|update on)\b", re.IGNORECASE)
_REPEAT_RE = re.compile(
    r"\b(another|second|third|additional|one more|repeat order)\b",
    re.IGNORECASE)
_STOP = set("the a an and or of to in for is are be with from by on at it "
            "this that please need want".split())


def _tokens(text) -> set:
    return {t for t in re.findall(r"[a-z0-9]+", str(text or "").lower())
            if t not in _STOP and len(t) > 2}


def _field(request, *names):
    for name in names:
        if isinstance(request, dict) and request.get(name) not in (None, ""):
            return request[name]
    return None


def _parse_date(value) -> Optional[datetime]:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y",
                "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(
            tzinfo=None)
    except ValueError:
        return None


def _text_of(request) -> str:
    return " ".join(str(_field(request, k) or "")
                    for k in ("subject", "body", "text", "item"))


def _similarity(new, existing) -> Tuple[float, List[str], Optional[int]]:
    score, reasons = 0.0, []
    new_req = _field(new, "requester", "from", "requester_name")
    old_req = _field(existing, "requester", "from", "requester_name")
    if new_req and old_req and str(new_req).lower() == str(old_req).lower():
        score += 0.28
        reasons.append("same requester")
    new_dept = _field(new, "department", "dept")
    old_dept = _field(existing, "department", "dept")
    if new_dept and old_dept and str(new_dept).lower() == str(old_dept).lower():
        score += 0.06
        reasons.append("same department")
    new_item = str(_field(new, "item") or "").lower()
    old_item = str(_field(existing, "item") or "").lower()
    new_text = _text_of(new)
    if new_item and old_item and (new_item in old_item or old_item in new_item):
        score += 0.28
        reasons.append("same item")
    elif old_item and old_item.split()[-1] in new_text.lower():
        score += 0.22
        reasons.append("item mentioned")
    new_vendor = str(_field(new, "vendor") or "").lower()
    old_vendor = str(_field(existing, "vendor") or "").lower()
    if new_vendor and old_vendor and (
            new_vendor in old_vendor or old_vendor in new_vendor):
        score += 0.14
        reasons.append("same vendor")
    new_amount = _field(new, "estimated_cost", "amount")
    old_amount = _field(existing, "estimated_cost", "amount")
    if new_amount and old_amount:
        try:
            ratio = (min(float(new_amount), float(old_amount))
                     / max(float(new_amount), float(old_amount)))
        except (TypeError, ValueError, ZeroDivisionError):
            ratio = 0.0
        if ratio >= 0.9:
            score += 0.14
            reasons.append("similar amount")
        elif ratio >= 0.7:
            score += 0.06
            reasons.append("amount in same range")
    new_qty = _field(new, "quantity")
    old_qty = _field(existing, "quantity")
    if new_qty and old_qty and int(new_qty) == int(old_qty):
        score += 0.04
        reasons.append("same quantity")
    new_date = _parse_date(_field(new, "date", "created_at", "received_at"))
    old_date = _parse_date(
        _field(existing, "date", "created_at", "received_at"))
    days = None
    if new_date and old_date:
        days = abs((new_date - old_date).days)
        if days <= 7:
            score += 0.08
            reasons.append(f"within {days} day(s)")
        elif days <= 30:
            score += 0.03
            reasons.append(f"within {days} day(s)")
    new_tokens, old_tokens = _tokens(new_text), _tokens(_text_of(existing))
    if new_tokens and old_tokens:
        jaccard = len(new_tokens & old_tokens) / len(new_tokens | old_tokens)
        if jaccard >= 0.25:
            score += round(0.10 * min(1.0, jaccard * 2), 3)
            reasons.append("shared wording")
    return min(score, 1.0), reasons, days


def find_duplicate_or_followup(new_request, existing_requests) -> Optional[Dict]:
    """Best match as a dict, or None when nothing is similar enough.

    Result: {matched_id, similarity, relationship, is_duplicate, reasons,
    days_apart}. relationship is follow_up, possible_duplicate or related.
    """
    if not isinstance(new_request, dict) or not existing_requests:
        return None
    text = " ".join(str(_field(new_request, k) or "")
                    for k in ("subject", "body", "text"))
    is_follow_up = bool(_FOLLOW_UP_RE.search(text)) or \
        new_request.get("intent") == "follow_up"
    is_repeat = bool(_REPEAT_RE.search(text))
    best = None
    for existing in existing_requests:
        if not isinstance(existing, dict):
            continue
        if _field(existing, "id") is not None and \
                _field(existing, "id") == _field(new_request, "id"):
            continue
        score, reasons, days = _similarity(new_request, existing)
        if best is None or score > best["similarity"]:
            best = {
                "matched_id": _field(existing, "id", "request_id"),
                "similarity": round(score, 3),
                "relationship": "related",
                "is_duplicate": False,
                "reasons": reasons,
                "days_apart": days,
            }
    if best is None or best["similarity"] < 0.45:
        return None
    if is_follow_up:
        best["relationship"] = "follow_up"
    elif (not is_repeat and best["similarity"] >= 0.85
            and "similar amount" in best["reasons"]
            and "same item" in best["reasons"]
            and "same requester" in best["reasons"]):
        # Strong evidence, still only a flag: trap rules make the final call.
        # Deliberate repeats ("another desk") stay "related" for P-05 checks.
        best["relationship"] = "possible_duplicate"
    return best
