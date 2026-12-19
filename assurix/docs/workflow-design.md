# Workflow design (Vikas)

Step order, owners, SLA and branch behaviour for the one procurement
workflow. Blueprint sections 3, 4 and 8.

## Step order (strictly sequential)

| # | Step | Owner | Policy | SLA |
|---|---|---|---|---|
| 1 | Select / type request (inbox or new text) | Employee | — | — |
| 2 | AI parse: intent + fields (fallback parser if LLM down) | AI Intake | — | instant |
| 3 | Confirm editable fields; missing fields asked, never guessed | Requester | P-10 | — |
| 4 | Intent routing: purchase / policy question / follow-up / onboarding | Engine | RAG / trap | instant |
| 5 | Trap scan across requests (split, duplicate, self-approval, vendor, bypass) | Trap detector | P-03/P-05/P-08/P-09 | instant |
| 6 | Policy check P-01…P-10, every result with policy code + reason | Rule engine | P-01…P-10 | instant |
| 7 | Quote collection (only if quotes missing) | Requester / Procurement | P-02 | 2 working days |
| 8 | IT security review (only for sensitive software/data) | IT Manager | P-03 | 2 working days |
| 9 | Budget check, or budget-exception approval if over budget | Finance / Finance Head | P-04 | 2 working days |
| 10 | Human approvals in P-01 order, named humans only | Line Mgr / Dept Head / Finance Head / Director | P-01, P-09 | 2 days each (1 if urgent, P-06) |
| 11 | Execute: notify → vendor email → PO (`approved_by` required) | Procurement + mock tools :9000 | P-09 | 1 working day |
| 12 | Delivery confirmation, then close | Requester | P-06 | — |

Every step writes audit history: who, when, which policy, reason (P-10).
Quote/budget preparation deliberately happens **before** Finance approval,
so the Finance queue (the bottleneck — see `analytics-findings.md`) is not
spent waiting for paperwork.

## Branches

| Condition | Behaviour | Policy |
|---|---|---|
| Missing amount/vendor/info | Pause before workflow creation; ask. Never guess money | P-10 |
| Policy question | Answer from retrieved policy text; no workflow | RAG |
| Follow-up / duplicate | Link to original, show status, no duplicate | Trap |
| Blacklisted vendor | Reject; notify Procurement | P-03 |
| Pending vendor | Pause until onboarding complete + approved | P-03 |
| Budget exceeded | Budget-exception step (Finance Head); never silently continue | P-04 |
| Sensitive software/data | IT security review before approval | P-03 |
| Reject / request changes | Reason recorded; return to requester or close rejected | P-09/P-10 |
| Approver on leave | Route to named delegate; no delegate → manager | P-07 |
| SLA breach | Reminder day 2, escalate day 3 — **never auto-approve** | P-06 |
| Self-approval | Reroute to approver's manager | P-08 |
| Mock tool down | Stay EXECUTING/BLOCKED with error; safe retry; never mark PO created | P-09/P-10 |

## State machine

`SUBMITTED → PARSED → POLICY_CHECKED → IN_PROGRESS → WAITING_APPROVAL →
APPROVED → EXECUTING → COMPLETED`, with `REJECTED`, `CHANGES_REQUESTED`
(returns to IN_PROGRESS after edit + re-check) and `BLOCKED` branches.
Only allowed transitions happen — pinned in `tests/test_policies.py`.
Double-clicking Approve or retrying execution must not create two approvals
or two POs (idempotency key per request, status checked in the same
transaction).
