"""LLM intake with automatic offline fallback.

Provider-agnostic OpenAI-compatible chat API, configured only by env:
  LLM_API_KEY   (absent -> fallback parser, demo still works offline)
  LLM_BASE_URL  (default https://api.openai.com/v1)
  LLM_MODEL     (default gpt-4o-mini)
  LLM_TIMEOUT_SECONDS (default 20)

The LLM only extracts fields. Output is parsed tolerantly (plain JSON,
markdown-fenced JSON, or JSON inside prose), validated and sanitized into
the shared schema, and cross-checked against the scored intent classifier.
Any failure falls back to the offline NLP parser with the same schema.
The AI never approves, invents policy, or writes workflow state.
"""
import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

from .fallback_parser import parse_fallback
from .intent import detect_intent
from .prompts import build_messages
from .schemas import INTENTS, normalize_result


def llm_configured() -> bool:
    return bool(os.environ.get("LLM_API_KEY"))


def extract_json_object(content: Any) -> Dict[str, Any]:
    """Parse an LLM reply into a dict, tolerating fences and prose."""
    if isinstance(content, dict):
        return content
    text = str(content or "").strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidates = []
    if fenced:
        candidates.append(fenced.group(1))
    candidates.append(text)
    brace = text.find("{")
    if brace >= 0:
        candidates.append(text[brace:text.rfind("}") + 1])
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("LLM reply contained no JSON object")


def _call_llm(text, context) -> Dict[str, Any]:
    base_url = os.environ.get(
        "LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": os.environ.get("LLM_MODEL", "gpt-4o-mini"),
        "messages": build_messages(text, context),
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    request = urllib.request.Request(
        base_url + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ["LLM_API_KEY"],
        },
        method="POST",
    )
    timeout = float(os.environ.get("LLM_TIMEOUT_SECONDS", "20"))
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"]
    return extract_json_object(content)


def parse_request(text, context=None, use_llm=True) -> Dict[str, Any]:
    """Extract structured fields from one request email -> dict (see schemas).

    context may carry trusted inbox metadata: subject, requester/from,
    date, department. Requester identity/date come from context, never
    guessed from the email body.
    """
    context = context or {}
    if use_llm and llm_configured():
        try:
            raw = _call_llm(text, context)
            if not isinstance(raw, dict) or raw.get("intent") not in INTENTS:
                raise ValueError("LLM returned an invalid intent")
            result = normalize_result(raw, parser_source="llm")
            # Cross-check: a confident rule-based intent beats a bad LLM
            # label for follow-up / policy / onboarding wording.
            rule = detect_intent(
                str(context.get("subject") or "") + " " + str(text))
            if (rule["intent"] in ("follow_up", "policy_question",
                                   "vendor_onboarding")
                    and rule["confidence"] >= 0.7
                    and result["intent"] == "purchase"):
                return parse_fallback(text, context)
            if not result["confidence"]:
                result["confidence"] = 0.8
            if not result["field_confidence"]:
                result["field_confidence"] = {
                    "intent": result["confidence"]}
            return result
        except Exception:
            pass  # any API/JSON failure -> identical-schema fallback below
    return parse_fallback(text, context)
