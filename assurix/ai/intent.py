"""Scored intent classification (classical NLP; also sanity-checks the LLM).

Each intent accumulates weighted signal scores instead of first-match-wins,
so mixed wording is handled sensibly: a policy question containing "buy"
still wins as policy_question, a follow-up naming an item stays follow_up,
and "add X as vendor so we can buy later" stays vendor_onboarding.
Confidence is calibrated from the winner's score and its margin over the
runner-up. Deterministic, stdlib only.
"""
import math
import re
from typing import Dict, List, Tuple

# (pattern, weight, signal label)
_SIGNALS: Dict[str, List[Tuple[re.Pattern, float, str]]] = {}


def _compile(intent: str, entries: List[Tuple[str, float, str]]) -> None:
    _SIGNALS[intent] = [(re.compile(p, re.IGNORECASE), w, label)
                        for p, w, label in entries]


_compile("follow_up", [
    (r"\bany (news|update)\b", 3.0, "any news/update"),
    (r"\bstatus of\b", 3.0, "status of"),
    (r"\bfollow(ing)?[ -]?up\b", 3.0, "follow up"),
    (r"\bwhat happened to\b", 3.0, "what happened to"),
    (r"\bwhen will\b.*\b(arrive|come|be delivered|reach)\b", 2.5, "when will it arrive"),
    (r"\b(it is|it's|this is) \w+ again\b", 2.0, "me again"),
    (r"\bsame \w+ again\b", 2.0, "same item again"),
    (r"\bstill waiting\b", 2.5, "still waiting"),
    (r"\breminder\b.*\b(request|order|approval)\b", 2.0, "reminder"),
    (r"\bupdate on (my|the|our)\b", 2.5, "update on"),
])

_compile("vendor_onboarding", [
    (r"\bonboard(ing)?\b", 3.0, "onboard"),
    (r"\badd\b.*\bas (a |our )?(new )?vendor\b", 3.0, "add as vendor"),
    (r"\bnew vendor\b", 2.5, "new vendor"),
    (r"\bregister\b.*\bvendor\b", 3.0, "register vendor"),
    (r"\bvendor (onboarding|registration)\b", 3.0, "vendor onboarding"),
    (r"\b(gst|pan|bank proof)\b.*\battached\b", 1.0, "vendor documents"),
])

_compile("policy_question", [
    (r"\bwhat (is|are) the (limit|policy|rule|process|procedure)\b", 3.0, "what is the limit/policy"),
    (r"\bhow (much|many)\b.*\b(can|need|required|allowed)\b", 2.5, "how much/many"),
    (r"\bhow many (quotes?|quotations?)\b", 3.5, "how many quotes"),
    (r"\bhow much\b.*\b(approval|limit)\b", 3.0, "how much approval"),
    (r"\bdo (i|we) need\b.*\b(approval|quotes?|permission)\b", 3.0, "do I need approval"),
    (r"\bwithout approval\b", 2.0, "without approval"),
    (r"\bwho approves\b", 3.0, "who approves"),
    (r"\b(am i|are we) allowed\b", 3.0, "am I allowed"),
    (r"\b(is it|is this) allowed\b", 3.0, "is it allowed"),
    (r"\bpolicy\b[^.]*\?", 2.0, "policy question"),
    (r"\bcan (i|we) (buy|order|purchase)\b[^.]*\?", 1.5, "can I buy?"),
    (r"\bwhat does (the )?policy say\b", 3.0, "what does policy say"),
    (r"\bapproval limit\b", 2.0, "approval limit"),
])

_compile("purchase", [
    (r"\b(buy|order|purchase|procure)\b", 2.0, "buy/order"),
    (r"\b(need|want|require|chahiye)\b", 1.5, "need/want"),
    (r"\b(renew|subscribe|subscription)\b", 2.0, "renew/subscribe"),
    (r"\bplease (print|arrange|get|send)\b", 1.5, "please arrange"),
    (r"\bquoted\b", 1.0, "quoted"),
    (r"\bcan i get\b", 1.5, "can I get"),
    (r"\bget (a|an|me|us)\b", 1.0, "get a"),
    (r"\buse \w+.*\bagain\b", 1.0, "use vendor again"),
])

_QUESTION_RE = re.compile(r"\?")
# Terse request style with money/item but no verb is handled by the parser.


def _score(text: str) -> Tuple[Dict[str, float], Dict[str, List[str]]]:
    scores: Dict[str, float] = {}
    signals: Dict[str, List[str]] = {}
    for intent, entries in _SIGNALS.items():
        total, labels = 0.0, []
        for pattern, weight, label in entries:
            if pattern.search(text):
                total += weight
                labels.append(label)
        scores[intent] = total
        signals[intent] = labels
    return scores, signals


def detect_intent(text) -> Dict:
    """Return {"intent", "confidence", "signals", "scores"}.

    ``scores`` is additive; older callers reading intent/confidence/signals
    are unaffected.
    """
    cleaned = " " + str(text or "").strip() + " "
    scores, signals = _score(cleaned)
    # A question about rules is not a purchase order, even if it says
    # "purchase"/"need": damp purchase signals when a policy signal fired.
    if scores.get("policy_question", 0) > 0 and "?" in cleaned:
        scores["purchase"] *= 0.4
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    best_intent, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0

    if best_score <= 0:
        if _QUESTION_RE.search(cleaned):
            return {"intent": "policy_question", "confidence": 0.45,
                    "signals": ["question mark"],
                    "scores": {k: round(v, 2) for k, v in scores.items()}}
        return {"intent": "unknown", "confidence": 0.3, "signals": [],
                "scores": {k: round(v, 2) for k, v in scores.items()}}

    # A bare purchase verb inside a clear question should not outrank a
    # policy/follow-up signal; weights already encode that, margin decides.
    margin = best_score - second_score
    confidence = 1.0 - math.exp(-0.55 * best_score)          # strength
    confidence *= 0.75 + 0.25 * min(1.0, margin / 2.0)       # separation
    confidence = round(max(0.4, min(0.97, confidence)), 3)
    return {
        "intent": best_intent,
        "confidence": confidence,
        "signals": signals[best_intent],
        "scores": {k: round(v, 2) for k, v in scores.items()},
    }
