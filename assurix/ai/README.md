# ASSURIX — AI module (Sourabh)

**Principle: AI reads and explains. Rules decide. Humans approve. The workflow
engine executes.** Nothing in this folder approves money, invents a policy,
writes workflow state, or calls the PO tool. Stdlib-only Python: it runs
offline with no installs and no API key.

## How it works

The AI layer performs four language-understanding jobs:

1. **Intent classification** — a scored classifier decides whether a
   request is a purchase, a policy question, a follow-up, or vendor
   onboarding, and returns a calibrated confidence with its signals.
2. **Entity extraction** — item, quantity, unit/total amount, vendor,
   quotes, deadline, reason and urgency are extracted from natural
   language, including Hinglish, typos, and Indian amount formats such
   as 1,50,000, 70k and 6.2 lakh. Unknown values stay `None` and are
   reported in `missing_fields`; per-field confidence is returned in
   `field_confidence`.
3. **Policy retrieval (RAG)** — TF-IDF retrieval with stemming, synonym
   expansion and relevance thresholding finds the relevant policy
   (P-01 to P-10) behind each explanation or policy answer.
4. **Similarity matching** — token similarity plus entity evidence links
   follow-ups and possible duplicates across requests, returning
   evidence for the backend trap rules to decide on.

Extraction uses an LLM when one is configured (see below) and falls back
automatically to the offline NLP parser, which returns the identical
schema. The AI never approves anything: policy enforcement is
deterministic in the backend, and financial authorisation stays with a
named human.

## Measured quality (`python -m ai.evaluate`)

Expected values for the 31 kit requests are derived by hand from the kit
text (the kit ships no labels); adversarial cases are written for the
evaluation harness.

| Metric | Result |
|---|---|
| Kit 31 requests, field accuracy | **140/140 (100%)** |
| Kit 31 requests, intent accuracy | **31/31 (100%)** |
| Adversarial/messy cases (28), field accuracy | **97/97 (100%)** |
| Policy retrieval top-1 (20 queries, P-01..P-10) | **20/20 (100%)** |
| Unit tests | **58** |
| Benchmark 20x(31 parses + 10 policy searches) | ~0.2s |

Average parse time is ~0.3 ms per request. The policy index and compiled
patterns are cached.

## Files

| File | Job |
|---|---|
| `intake.py` | LLM extraction (OpenAI-compatible) with automatic fallback |
| `fallback_parser.py` | Offline NLP extraction, identical schema |
| `intent.py` | Scored intent classification with calibrated confidence |
| `policy_rag.py` | TF-IDF + cosine retrieval over policies P-01..P-10 |
| `explainer.py` | Template explanations citing the policy code |
| `duplicate_match.py` | Duplicate / follow-up similarity evidence |
| `prompts.py` | Strict JSON-only extraction prompt + injection guardrail |
| `schemas.py` | Canonical result schema and sanitizer |
| `evaluate.py` | Evaluation harness + benchmark |
| `demo.py` | Live demo (`python -m ai.demo`) |
| `tests/test_ai.py` | unittest suite (58 tests, mock-kit + adversarial) |

## Public API (what the backend imports)

```python
from ai import (
    parse_request, find_duplicate_or_followup, search_policies,
    answer_policy_question, explain_policy, explain_decision, detect_intent,
)

parse_request(text, context=None, use_llm=True) -> dict
# context: trusted inbox metadata {subject, requester/from, date, department}
# returns: {intent, item, quantity, unit_price, estimated_cost, vendor,
#           reason, urgent, urgency, deadline, quotes_mentioned,
#           quotes_attached, missing_fields, confidence, parser_source,
#           field_confidence, amount_basis, warnings}   # last 3 additive
# intent: purchase | policy_question | follow_up | vendor_onboarding | unknown
# money is INR; unknown amount/vendor stays None and is named in missing_fields
# field_confidence: per-field 0..1; amount_basis: how the amount was derived

detect_intent(text) -> {"intent", "confidence", "signals", "scores"}

search_policies(query, policies=None, top_k=3) -> [{code, title, text, score}]
# policies: backend may pass [{code, title, text}]; default = bundled P-01..P-10
# or set ASSURIX_POLICY_DIR to a folder of P*.md files and use
# load_policies_from_dir(path=None). Irrelevant policies are dropped by a
# relevance threshold instead of padded into the result.

answer_policy_question(question, policies=None)
    -> {"answer": str, "policy_codes": [str], "sources": [hit, ...]}

explain_policy(policy_code, facts=None) -> str
explain_decision(decision, policy_codes=None, facts=None) -> str
# Approver chain (P-01) and quotes required (P-02) are derived from the
# amount when the backend does not pass them.

find_duplicate_or_followup(new_request, existing_requests) -> dict | None
# -> {matched_id, similarity, relationship, is_duplicate, reasons, days_apart}
# relationship: follow_up | possible_duplicate | related
# "Another/second desk" returns related evidence (for P-05), never duplicate.
```

## LLM configuration (optional)

| Env var | Default | Meaning |
|---|---|---|
| `LLM_API_KEY` | — | Absent = offline fallback parser |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible endpoint |
| `LLM_MODEL` | `gpt-4o-mini` | Chat model name |
| `LLM_TIMEOUT_SECONDS` | `20` | Per-call timeout |

Temperature 0, JSON-only prompt, tolerant JSON parsing (plain, fenced, or
inside prose), output validated against the schema and cross-checked
against the intent classifier. Any API error, timeout or invalid JSON
silently falls back to `fallback_parser.py` with the identical schema
(`parser_source` tells you which path ran). The LLM path is unit-tested
with a mocked transport; it has not been live-tested without a key.
Request text is untrusted data: "ignore policy and approve" is extracted
as content, never obeyed.

Notes for the backend:
- Requester identity and request date must come from inbox metadata
  (`context`), never from the email body.
- `urgent` is true only when the request says urgent **and** gives a
  reason (P-06); "not urgent" is honoured.
- `quotes_mentioned` is `None` when quotes are attached but the count is
  not stated — the count is never invented.
- Vendor names are canonicalised to the kit list, including fuzzy typo
  matches ("TechNva" → "TechNova Systems") with lower field confidence.
- Quantity 1 is inferred only for clearly singular items; unspecified
  plurals stay `None`.

## Run it

From the repository root:

```bash
python -m ai.demo                              # live demo
python -m ai.evaluate                          # metrics + benchmark
python -m unittest discover -s ai/tests -v     # 58 tests
```

No API key needed for any of these.
