"""Offline NLP extraction parser. Same schema as the LLM path.

Classical NLP, stdlib only: scored intent classification, entity extraction
(item / quantity / amount / vendor / quotes / deadline / reason), fuzzy
vendor-alias matching, and context-scored amount disambiguation. Used when
no LLM key is configured, the API fails, or its JSON is invalid, so the demo
works with no internet. It extracts only what the text states and reports
per-field confidence; unknown values stay None.
"""
import difflib
import re
from typing import Dict, List, Optional, Tuple

from .intent import detect_intent
from .schemas import normalize_result

# Canonical vendor names from the mock kit, with the aliases people type.
VENDOR_ALIASES = {
    "technova systems": "TechNova Systems",
    "technova": "TechNova Systems",
    "apex it traders": "Apex IT Traders",
    "apex it": "Apex IT Traders",
    "apex": "Apex IT Traders",
    "karnataka furniture works": "Karnataka Furniture Works",
    "karnataka furniture": "Karnataka Furniture Works",
    "sahyadri office supplies": "Sahyadri Office Supplies",
    "sahyadri": "Sahyadri Office Supplies",
    "greenleaf stationers": "Greenleaf Stationers",
    "greenleaf": "Greenleaf Stationers",
    "quickfix electricals": "QuickFix Electricals",
    "quickfix": "QuickFix Electricals",
    "blueriver logistics": "BlueRiver Logistics",
    "blueriver": "BlueRiver Logistics",
    "blue river": "BlueRiver Logistics",
    "clouddesk software": "CloudDesk Software",
    "clouddesk": "CloudDesk Software",
    "datasafe analytics": "DataSafe Analytics",
    "datasafe": "DataSafe Analytics",
    "shree ganesh traders": "Shree Ganesh Traders",
    "shree ganesh": "Shree Ganesh Traders",
}
# Longest alias first so "apex it traders" beats "apex".
_ALIASES_SORTED = sorted(VENDOR_ALIASES, key=len, reverse=True)

# Ordered specific-first so "printer ink" wins over "printer".
# (keyword, canonical item, singularizable)
ITEM_KEYWORDS = [
    ("visitor passes", "visitor passes", False),
    ("standing desk", "standing desk", True),
    ("printer ink", "printer ink", False),
    ("cleaning supplies", "cleaning supplies", False),
    ("spare parts", "spare parts", False),
    ("lobby furniture", "lobby furniture", False),
    ("festival hampers", "festival hampers", False),
    ("forklift service", "forklift service", True),
    ("clouddesk licences", "CloudDesk licences", False),
    ("clouddesk licenses", "CloudDesk licences", False),
    ("cloud licences", "CloudDesk licences", False),
    ("cloud licenses", "CloudDesk licences", False),
    ("licences", "licences", False),
    ("licenses", "licences", False),
    ("datasafe", "DataSafe Analytics subscription", True),
    ("hr analytics", "HR analytics software", False),
    ("wireless mouse", "wireless mouse and keyboards", False),
    ("laptops", "laptop", True), ("laptop", "laptop", True),
    ("notebook computer", "laptop", True),
    ("monitors", "monitor", True), ("monitor", "monitor", True),
    ("headsets", "headset", True), ("headset", "headset", True),
    ("chairs", "chair", True), ("chair", "chair", True),
    ("ssds", "SSD", True), ("ssd", "SSD", True),
    ("whiteboards", "whiteboard", True), ("whiteboard", "whiteboard", True),
    ("keyboards", "keyboard", True), ("keyboard", "keyboard", True),
    ("mouse", "wireless mouse and keyboards", False),
    ("printer", "printer", True), ("charger", "charger", True),
    ("safety gloves", "safety gloves", False),
    ("gloves", "safety gloves", False),
    ("server", "server", True),
    ("desks", "desk", True), ("desk", "desk", True),
    ("stationery", "stationery", False), ("software", "software", False),
    ("cables", "cables", False), ("parts", "parts", False),
]

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "fifteen": 15, "twenty": 20,
    # Hinglish quantity words (ek/teen/char/paanch are unambiguous;
    # "do" is omitted because it is also an English verb).
    "ek": 1, "teen": 3, "char": 4, "paanch": 5, "panch": 5,
}
_NUM_WORD_RE = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))

_AMOUNT_RE = re.compile(
    r"(₹|rs\.?|inr)?\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*"
    r"(lakh|lac|crore|cr|thousand|k)?\b", re.IGNORECASE)
_WORD_AMOUNT_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\s+"
    r"(lakh|lac|crore|thousand)\b", re.IGNORECASE)
_EACH_RE = re.compile(
    r"(?:₹|rs\.?|inr)?\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*"
    r"(lakh|lac|crore|k)?\s*(?:each|per\s+(?:unit|piece|item|licence|license|user))\b",
    re.IGNORECASE)
_WORD_EACH_RE = re.compile(
    r"\b([a-z]+(?:-[a-z]+)?)\s+thousand\s+each\b", re.IGNORECASE)


def _amount_value(number_text: str, suffix: Optional[str]):
    value = float(number_text.replace(",", ""))
    suffix = (suffix or "").lower()
    multipliers = {"lakh": 100_000, "lac": 100_000, "crore": 10_000_000,
                   "cr": 10_000_000, "thousand": 1_000, "k": 1_000}
    value *= multipliers.get(suffix, 1)
    return int(value) if float(value).is_integer() else value


class _Candidate:
    __slots__ = ("start", "end", "value", "score", "basis")

    def __init__(self, start, end, value):
        self.start, self.end, self.value = start, end, value
        self.score, self.basis = 0.0, "stated_amount"


def _amount_candidates(text: str) -> List[_Candidate]:
    """Money-looking numbers with context scores for disambiguation."""
    lowered = text.lower()
    candidates: List[_Candidate] = []
    for match in _AMOUNT_RE.finditer(text):
        currency, number, suffix = match.group(1), match.group(2), match.group(3)
        before = lowered[max(0, match.start() - 28):match.start()]
        after = lowered[match.end():match.end() + 24]
        if re.search(r"\b(before|by|on) the\s*$", before):
            continue  # a date like "before the 15th"
        if after[:2] in ("th", "st", "nd", "rd"):
            continue
        if re.search(r"\b(19|20)\d{2}\s*$", number) and not suffix:
            continue  # a year
        value = _amount_value(number, suffix)
        money_like = ("," in number or suffix or currency or value >= 1000)
        if not money_like:
            continue
        if re.search(r"\b(quotes?|vendors?|users?|licences?|licenses?|"
                     r"people|employees?|days?|%|percent)\s*$", before):
            continue
        cand = _Candidate(match.start(), match.end(), value)
        # Context scoring: quote/total language beats budget-cap language.
        if re.search(r"\b(quoted|quote of|price|cost|total|amount|for|"
                     r"around|about|approx|lagbhag|worth)\b[^.]{0,18}$", before):
            cand.score += 2.0
            cand.basis = "quoted_amount" if "quot" in before else "stated_total"
        if re.search(r"^\s*(total|only|a year|per year|per month|monthly|"
                     r"annually)\b", after):
            cand.score += 2.0
            cand.basis = "stated_total"
        if re.search(r"\b(budget|up to|maximum|max|limit|within)\b[^.]{0,18}$",
                     before):
            cand.score -= 2.5
            cand.basis = "budget_cap"
        if currency:
            cand.score += 0.5
        if "," in number:
            cand.score += 0.5
        candidates.append(cand)
    for match in _WORD_AMOUNT_RE.finditer(text):
        value = NUMBER_WORDS[match.group(1).lower()] * (
            10_000_000 if match.group(2).lower() == "crore"
            else 100_000 if match.group(2).lower() in ("lakh", "lac")
            else 1_000)
        cand = _Candidate(match.start(), match.end(), value)
        cand.score = 1.5
        candidates.append(cand)
    return candidates


def _fuzzy_vendor(text: str) -> Tuple[Optional[str], float]:
    """Exact alias match, else fuzzy token match with a strict threshold."""
    lowered = " " + re.sub(r"[^a-z0-9 ]", " ", text.lower()) + " "
    lowered = re.sub(r"\s+", " ", lowered)
    for alias in _ALIASES_SORTED:
        if f" {alias} " in lowered or f" {alias}," in text.lower():
            return VENDOR_ALIASES[alias], 0.95
    tokens = [t.lower() for t in re.findall(r"[A-Za-z]+", text)
              if len(t) >= 5 and t[0].isupper()]
    best, best_ratio = None, 0.0
    for token in tokens:
        for alias in _ALIASES_SORTED:
            head = alias.split()[0]
            if (len(head) < 5 or abs(len(head) - len(token)) > 2
                    or head[0] != token[0]):
                continue
            matcher = difflib.SequenceMatcher(None, token, head)
            if matcher.real_quick_ratio() < 0.82 or \
                    matcher.quick_ratio() < 0.82:
                continue
            ratio = matcher.ratio()
            if ratio > best_ratio:
                best, best_ratio = VENDOR_ALIASES[alias], ratio
    if best and best_ratio >= 0.82:
        return best, round(0.55 + 0.35 * best_ratio, 3)
    return None, 0.0


def _extract_vendor(text: str, intent: str) -> Tuple[Optional[str], float]:
    lowered = text.lower()
    if "any vendor" in lowered or "no vendor" in lowered:
        return None, 0.9
    vendor, confidence = _fuzzy_vendor(text)
    if vendor:
        return vendor, confidence
    # New/unknown vendor names: capture TitleCase names after cue phrases.
    patterns = [
        r"onboard\s+([A-Z][A-Za-z&]*(?:\s+[A-Z][A-Za-z&]*){0,3})",
        r"add\s+([A-Z][A-Za-z&]*(?:\s+[A-Z][A-Za-z&]*){0,3})\s+as\s+(?:a\s+)?(?:new\s+)?vendor",
        r"register\s+([A-Z][A-Za-z&]*(?:\s+[A-Z][A-Za-z&]*){0,3})\s+as",
        r"vendor[:\s]+([A-Z][A-Za-z&]*(?:\s+[A-Z][A-Za-z&]*){0,3})",
        r"from\s+([A-Z][A-Za-z&]*(?:\s+[A-Z][A-Za-z&]*){0,3})",
    ]
    stop = {"the", "a", "an", "for", "please", "today", "tomorrow"}
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            name = match.group(1).strip(" .")
            words = [w for w in name.split() if w.lower() not in stop]
            if words:
                return " ".join(words), 0.7
    return None, 0.0


_ITEM_PATTERNS = [
    (re.compile(r"\b" + re.escape(keyword) + r"\b"), keyword, item, sing)
    for keyword, item, sing in ITEM_KEYWORDS
]


def _extract_item(text: str) -> Tuple[Optional[str], bool, float, Optional[str]]:
    lowered = text.lower()
    for pattern, keyword, item, singularizable in _ITEM_PATTERNS:
        if pattern.search(lowered):
            return item, singularizable, 0.9, keyword
    return None, False, 0.0, None


def _extract_quantity(text: str, item: Optional[str],
                      singularizable: bool,
                      keyword: Optional[str] = None) -> Tuple[Optional[int], float]:
    lowered = text.lower()
    # Explicit formats first: "qty: 4", "4 nos", "laptops x4", "x 4".
    match = re.search(r"\b(?:qty|quantity)\s*[:=]?\s*(\d{1,4})\b", lowered)
    if match:
        return int(match.group(1)), 0.95
    match = re.search(r"\b(\d{1,4})\s*(?:nos?\.?|pcs?\.?|units?|pieces?)\b",
                      lowered)
    if match:
        return int(match.group(1)), 0.9
    if item:
        head = item.split()[-1].lower()
        head = head.rstrip("s") if head.endswith("s") else head
        # "laptops x4" / "laptop x 4"
        match = re.search(re.escape(head) + r"s?\s*x\s*(\d{1,4})\b", lowered)
        if match:
            return int(match.group(1)), 0.9
        # Number words first: "five headsets", "teen laptops", "one server"
        match = re.search(
            r"\b(" + _NUM_WORD_RE + r")\s+(?:\w+\s+)?" + re.escape(head)
            + r"s?\b", lowered)
        if match:
            return NUMBER_WORDS[match.group(1)], 0.9
        # "4 monitors", "5 wireless mouse and keyboards", "200 visitor passes"
        # (?<![\d,]) stops "72,000 for one laptop" yielding quantity 0.
        match = re.search(
            r"(?<![\d,])\b(\d{1,4})\s+(?:\w+\s+){0,3}?" + re.escape(head)
            + r"s?\b",
            lowered)
        if match and 1 <= int(match.group(1)) < 1000:
            # Guard: "3 quotes ... laptop" must not become quantity 3.
            between = lowered[match.start():match.end()]
            if "quote" not in between and "vendor" not in between:
                return int(match.group(1)), 0.95
        # Singular inference only when clearly singular.
        if singularizable:
            if re.search(r"\b(a|an|one|ek|another|new)\s+(?:\w+\s+)?"
                         + re.escape(head) + r"\b", lowered):
                return 1, 0.8
            if re.search(r"\bget a new one\b", lowered) or \
                    re.search(r"\bmy " + re.escape(head) + r"\b", lowered):
                return 1, 0.7
            # Bare singular mention ("Printer for the front office",
            # "Server chahiye") with no plural form anywhere -> quantity 1.
            if keyword and not keyword.endswith("s") and not re.search(
                    r"\b" + re.escape(head) + r"s\b", lowered):
                return 1, 0.65
    return None, 0.0


def _extract_quotes(text: str) -> Tuple[Optional[int], bool]:
    lowered = text.lower()
    if re.search(r"\b(no|zero|none)\s+(other\s+)?(quotes?|quotations?)\b",
                 lowered) or "no quotes yet" in lowered:
        return 0, False
    patterns = [
        r"\b(\d+|" + _NUM_WORD_RE + r")\s+(?:written\s+)?(?:quotes?|quotations?)\b",
        r"\b(?:quotes?|quotations?)\s+(?:attached\s+)?from\s+(\d+|"
        + _NUM_WORD_RE + r")\s+vendors?\b",
        r"\b(\d+|" + _NUM_WORD_RE + r")\s+quotations?\s+(?:received|attached)\b",
        r"\bonly\s+(one|a single)\s+quote\b",
        r"\bsingle[ -]source\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            token = match.group(1) if match.groups() else "one"
            if token in ("a single", "single"):
                return 1, True
            return (int(token) if token.isdigit()
                    else NUMBER_WORDS[token]), True
    if re.search(r"\bquotes?\s+attached\b", lowered):
        return None, True  # attached, count not stated -- do not invent
    if re.search(r"\bquoted\b", lowered):
        return 1, False
    return None, False


def _extract_reason(text: str) -> Optional[str]:
    lowered = text.lower()
    known = [
        ("keeps crashing", "current laptop keeps crashing"),
        ("line is down", "packing line is down"),
        ("new joiners", "for new joiners"),
        ("naye joiners", "for new joiners"),
        ("audit team", "for the audit team"),
        ("support team", "for the support team"),
        ("dev team", "for the dev team"),
        ("hr analytics", "for HR analytics"),
        ("for training", "for training"),
        ("front office", "for the front office"),
        ("changed ownership", "vendor changed ownership"),
    ]
    for phrase, reason in known:
        if phrase in lowered:
            return reason
    match = re.search(r"\b(?:because|since|due to)\s+([^.,;]+)", text,
                      re.IGNORECASE)
    if match:
        return match.group(1).strip()
    match = re.search(r"\bfor the (\w+(?: \w+)? team)\b", lowered)
    return f"for the {match.group(1)}" if match else None


def _extract_deadline(text: str) -> Optional[str]:
    lowered = text.lower()
    match = re.search(r"\bbefore the (\d{1,2}(?:st|nd|rd|th)?)\b", lowered)
    if match:
        return "before the " + match.group(1)
    match = re.search(
        r"\bby\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
        r"tomorrow|next week|eod|end of day)\b", lowered)
    if match:
        return "by " + match.group(1)
    if re.search(r"\btoday\b", lowered):
        return "today"
    if re.search(r"\btomorrow\b", lowered):
        return "tomorrow"
    match = re.search(r"\bby\s+(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\b", text)
    if match:
        return "by " + match.group(1)
    match = re.search(
        r"\bby\s+(\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b",
        lowered)
    return "by " + match.group(1) if match else None


def _is_urgent(text: str, reason: Optional[str]) -> bool:
    lowered = text.lower()
    if re.search(r"\bnot urgent\b|\bno urgency\b|\bwhenever possible\b",
                 lowered):
        return False
    urgent_word = bool(re.search(
        r"\b(urgent|urgently|asap|immediately|emergency)\b", lowered))
    emergency_reason = bool(re.search(
        r"\b(line is down|system is down|server down|production stopped|"
        r"cannot work|not working)\b", lowered))
    # P-06: urgent counts only with a reason.
    return bool((urgent_word and (reason or emergency_reason))
                or (emergency_reason and urgent_word))


def parse_fallback(text, context=None) -> Dict:
    """Extract structured fields with classical NLP. Never approves."""
    context = context or {}
    full = str(text or "")
    subject = str(context.get("subject") or "")
    if subject and subject.lower() not in full.lower():
        full = subject + ". " + full

    intent_info = detect_intent(full)
    intent = intent_info["intent"]
    item, singularizable, item_conf, item_keyword = _extract_item(full)
    vendor, vendor_conf = _extract_vendor(full, intent)
    quantity, quantity_conf = _extract_quantity(
        full, item, singularizable, item_keyword)
    quotes, quotes_attached = _extract_quotes(full)
    reason = _extract_reason(full)
    warnings: List[str] = []

    unit_price = None
    estimated_cost = None
    amount_basis = None
    amount_conf = 0.0
    each = _EACH_RE.search(full)
    if each:
        unit_price = _amount_value(each.group(1), each.group(2))
    else:
        word_each = _WORD_EACH_RE.search(full)
        if word_each:
            token = word_each.group(1).lower()
            parts = token.split("-")
            if all(p in NUMBER_WORDS for p in parts):
                unit_price = sum(NUMBER_WORDS[p] for p in parts) * 1000 \
                    if len(parts) == 1 else \
                    (NUMBER_WORDS[parts[0]] * 10 + NUMBER_WORDS[parts[1]]) * 1000 \
                    if len(parts) == 2 else None
    candidates = _amount_candidates(full)
    if unit_price is not None and quantity:
        computed = quantity * unit_price
        stated = [c for c in candidates if c.value == computed]
        estimated_cost = computed
        amount_basis = "unit_price_x_quantity"
        amount_conf = 0.95 if stated else 0.9
    elif candidates:
        pool = [c for c in candidates if c.value != unit_price] or candidates
        best = max(pool, key=lambda c: (c.score, c.value))
        estimated_cost = best.value
        amount_basis = best.basis
        amount_conf = 0.9 if best.score >= 2 else 0.75
        if len({c.value for c in pool}) > 1:
            warnings.append(
                "multiple amounts found; estimated_cost chosen by context")
            amount_conf = min(amount_conf, 0.7)
    if intent in ("policy_question", "follow_up"):
        estimated_cost = None
        unit_price = None
        amount_basis = None
    elif intent == "unknown" and item and estimated_cost is not None:
        intent = "purchase"  # terse style: "Printer ink ..., about 6,500."
    if intent == "vendor_onboarding":
        estimated_cost = None
        unit_price = None

    urgent = _is_urgent(full, reason)
    field_confidence = {
        "intent": intent_info["confidence"],
        "item": item_conf if item else 0.0,
        "quantity": quantity_conf if quantity else 0.0,
        "vendor": vendor_conf if vendor else 0.0,
        "estimated_cost": amount_conf if estimated_cost is not None else 0.0,
    }
    found = [field_confidence[k] for k in ("item", "vendor", "estimated_cost")
             if field_confidence[k] > 0]
    if intent == "purchase":
        confidence = round(
            0.35 + 0.6 * (sum(found) / 3 if found else 0), 3)
    else:
        confidence = intent_info["confidence"]

    return normalize_result({
        "intent": intent,
        "item": item,
        "quantity": quantity,
        "unit_price": unit_price,
        "estimated_cost": estimated_cost,
        "vendor": vendor,
        "reason": reason,
        "urgent": urgent,
        "deadline": _extract_deadline(full),
        "quotes_mentioned": quotes,
        "quotes_attached": quotes_attached,
        "confidence": confidence,
        "field_confidence": field_confidence,
        "amount_basis": amount_basis,
        "warnings": warnings,
    }, parser_source="fallback")
