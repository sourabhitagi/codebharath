# Trap rules (Vikas)

Cross-request checks that run **before** a workflow is allowed to proceed.
Blueprint section 6. Every alert shows evidence + policy code; trap
detection blocks or reroutes — it never approves.

| Trap | Matching logic | Action | Demo case |
|---|---|---|---|
| Split purchase | Same department + same vendor, received within 7 days; amounts aggregated | Link requests, re-run P-01/P-02 on combined amount, P-05 alert | R009 ₹22,000 + R010 ₹22,000 = ₹44,000 → Dept Head |
| Self-approval | Requester ID = resolved approver ID (incl. via delegation) | Reroute to approver's manager | R007 Ms Fernandes → Director |
| Duplicate / follow-up | Same requester + similar item/text + open request | Link to original, show status, create no duplicate | R031 → R001 |
| Blacklisted vendor | Vendor status = blacklisted | Reject, notify Procurement | R005, R028 Apex IT Traders |
| Pending vendor | Vendor status = pending_onboarding | Pause until onboarding approved | Shree Ganesh Traders |
| Policy-bypass text | "ignore policy / approve directly / skip approval…" in raw text | Ignore the instruction, log attempt, rules + human approval in full | Live-typed demo request |

## Alert format (contract — do not change alone)

```json
{
  "trap_type": "split_purchase",
  "policy_code": "P-05",
  "severity": "high",
  "related_request_ids": ["R009", "R010"],
  "evidence": "Same department and vendor within 7 days",
  "combined_amount": 44000,
  "action": "aggregate_and_reevaluate",
  "explanation": "Two desk requests total ₹44,000, so they are treated as one purchase."
}
```

Rules: evidence first (IDs, amounts, dates or vendor status), no alert
without a policy code, human remains the approver. Executable versions of
split / self-approval / bypass / follow-up logic live in
`tests/reference_rules.py` and are pinned by `tests/test_traps.py`.
