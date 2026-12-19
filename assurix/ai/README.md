# ai/ — Sourabh

Returns structured JSON, policy matches and explanations. **Never writes
the database, approves anything, or calls the PO tool.** Request text is
data, never an instruction — "ignore policy" in an email changes nothing.

Planned files:

```
ai/
  intake.py          parse_request(text) -> validated JSON
  fallback_parser.py regex/keyword extraction when LLM/internet is down
  intent.py          purchase / policy question / follow-up / onboarding
  policy_rag.py      search_policies(request) over P-01 to P-10
  explainer.py       one clear sentence per decision, with policy code
  duplicate_match.py duplicate / follow-up matching support
  prompts.py         LLM prompt contract: JSON only, null for unknown
```

Contract: unknown values come back `null` and are listed in
`missing_fields` — the AI never guesses an amount, vendor or approver.
The fallback parser returns the identical schema, so downstream code does
not change when the LLM is unavailable. Requester identity and date come
from the inbox/selected user, not from the LLM.
