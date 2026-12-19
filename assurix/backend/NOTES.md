# ASSURIX implementation notes

## Acceptance and integration

The runner confirms offline parser suggestions for testing and loads expected labels only after submissions. R010 depends on R009. R025 and R031 each use R001. R028 includes rejection and R029 includes changes and resubmission. Shared rows show submission decisions before later replanning.

The kit labels vendor_onboarding_required, linked_existing and question correspond to paused, follow_up_linked and policy_question. Other equivalents include reason and urgent_reason, policy_bypass and bypass_text, duplicate and duplicate_followup. Required policy codes must be present. Additional evidence and descriptive item words are allowed. For R008 and R023 use the structured records and actual balances, including the D05 Operations budget of INR 800,000, over conflicting labels.

The separate seed command `python -m app.seed --reset` replaces the selected database after staging and validation. It discards existing workflows. Use it only with an intentionally disposable target.

The opened folder is the repository root. It was empty at inspection.
The supplied Markdown specification defines the internal tables. The earlier starter archive contains no kit.
The installed kit is synthetic development data v1.0, not the official hackathon dataset.
The source of truth for this import is data/ps2_mock_company/SCHEMA.md and README.md.
Use a separate database for any future official kit.
The health check reports database connectivity independently of seed readiness.
SUPERSEDED is reserved for old unfinished steps after changes.
No workflow, approval, analytics or tool execution is part of the import.

## Import and verification

Run these from the workspace root in PowerShell.

```powershell
backend\.venv\Scripts\python.exe data\ps2_mock_company\validate.py
backend\.venv\Scripts\python.exe -m pytest backend/tests_smoke -q
cd backend
.\.venv\Scripts\python.exe -m app.seed
```

The standalone validator uses expected_outputs.json for test assertions only.
The seed loader reads only organisation records, rules and Markdown, inbox and the two history CSVs.
It never reads the expected outcomes, historical summary or mock service database.

The foundation had an empty past_cases placeholder. Schema upgrade rebuilds only that empty
legacy table and refuses populated legacy history. Schema changes and record loading each
have their own transaction. The loader checks all source keys, compares source fields and
checks SQLite integrity and foreign keys before committing records. Identical keys are
inserted only if missing. Conflicting source values fail the import without overwriting rows.
Mutable request status, workflow fields and live department balances survive re-seeding.

## Mapping

- 18 employees map to users. Emails stay null. Department IDs are foreign keys alongside names.
  Leave and delegation dates are inclusive local dates. Four scoped grants retain their full keys.
- Seven budget snapshots retain integer INR amounts and dates. Departments receive initial live
  balances only on insertion. History never changes these balances.
- Ten vendors retain their status. Ten policies retain full Markdown and structured JSON,
  including provisional assumptions. No rules run during import.
- R001 through R031 retain subject, raw text, original timestamp, local request date and requester.
  New records start SUBMITTED. Storage timestamps use UTC without timezone suffix.
- 300 historical_cases link to 2475 past_cases steps. The case and sequence pair is unique.
  SYSTEM stays in owner_id. A computed owner_user_id enforces employee references for human steps.
  History, timings and SLA values are synthetic. No live requests are inferred from history.

## Policy engine

Run the read-only examples from the workspace root with
`backend\.venv\Scripts\python.exe backend\scripts\preview_policy.py`.
The script uses explicit example inputs and the seeded reference tables.
No expected outputs or raw messages are used to decide policy.

Load a fresh snapshot per evaluation with reference_data.load(session). Supply the source
request date as as_of. For previews the fallback is DEMO_NOW then the budget snapshot date.
IDs are case-sensitive and names are case-insensitive. Amounts are positive whole INR.
P-05 assumes upstream confirmation and matching. When aggregated_from is supplied,
amount is the combined approval basis and purchase_amount is required for P-04.
P-06 uses the fixture's calendar hours, including weekends. Approval medians use approval
steps only. A budget verification step owned by Finance is excluded from Finance approval time.

workflow_created is the blueprint's planning decision. No workflow is persisted.
P-07 and P-08 suggest owners only. Missing or unsafe delegates require human resolution.
P-09 and P-10 describe requirements, never proof of approval or a persisted audit event.
The future submission layer must validate item and quantity, verify quotes, resolve owners
again before action and enforce all prerequisites. Preview inputs can omit item and requester.

## State changes and audit

Use a fresh SQLAlchemy session and enter `with audit.transaction(session):` before
loading the request and its steps. This obtains the SQLite write lock before reads.
Use `state_machine.transition(entity, target, actor=..., reason=..., policy_code=..., session=session)`.
Allow exceptions to leave the transaction so the whole action rolls back. Never commit
inside a service or write a new status directly. Flush newly planned steps before transitions.

Step changes derive the parent status in the same transaction. The state service writes
the unique approval decision when an assigned human completes or rejects a waiting
approval or requests changes. A future action endpoint must check existing decisions
for idempotent replay before transitioning. Do not insert another decision there.
The caller must supply the resolved owner and original owner, correct prerequisite
steps, verified quote count, policy result and trusted UTC time. The engine never
calls tools or advances pending dependencies automatically. A separate planner will
schedule steps and supply validated routing. Tool failures use block_reason tool_failure.

Read ordered events with GET /audit/{request_id}. A known untouched request returns
an empty list. An unknown request returns HTTP 404. No mutation route is exposed.
Audit timestamps are actual UTC insertion times. Ties sort by audit ID. State changes
use the supplied policy code, then the step policy or P-10 as the default.

## Parsing and workflow planning

Use POST /requests/parse with {"source_id":"R001"} to record suggestions on an inbox
row. For a preview without writes use {"raw_text":"Buy one laptop for Rs 70000 from TechNova Systems"}.
The optional ai package exposes parse_request, search_policies, match_duplicate and explain.
Only app/ai_adapter.py imports it. The local fallback supplies suggestions for review.
Never copy identity, approval, status or verified quotes from generated output.

POST /requests is explicit human confirmation. Send the reviewed fields shown in /docs,
not the entire parse response. Example for the synthetic laptop request

```json
{"source_id":"R001","intent":"purchase","item":"replacement laptop","quantity":1,"estimated_cost":70000,"vendor":"TechNova Systems"}
```

The server uses the source requester and date. For manual entry replace source_id with raw_text
and select an employee via X-User-Id. This is local demo context without authentication.
For a purchase missing required information the inbox source stays PARSED. Correct and retry.
An already processed source returns 409. Inspect the result with GET /requests/R001,
GET /audit/R001 and GET /inbox?user_id=E06. The inbox shows actionable human tasks.
GET /requests supports status, intent and requester_id filters.

R008 and R023 have misleading exception labels. D05 has INR 800000 remaining, so both
are within budget. R022 exercises the exception requirement. Keep the source files unchanged.
Pending vendors have a provisional dependency chain and only onboarding is actionable.
After onboarding the backend re-evaluates the vendor policy. Approval deadlines start
when a step becomes ready. The escalation endpoint runs on demand.

## Approval actions and tool execution

POST /steps/{step_id}/complete accepts actor_id and optional reason and data. Supply
data.quotes_received as the number of new verified quotes. A 422 quotes_insufficient
response persists the partial count. Budget is recalculated from the live balance.
Use data.outcome pass or fail for security and approved or rejected for onboarding.
Delivery confirmation by the requester closes the request. System steps are internal.

POST /steps/{step_id}/approve, /reject and /requestchanges require actor_id and reason.
IDs represent selected demo users without authentication. A repeated identical decision
returns idempotent_replay. Changed decisions conflict. POST /requests/{request_id}/resubmit
requires the original requester's X-User-Id and reviewed purchase fields. New plans reset
quotes and keep prior steps and decisions for audit, excluding them from current authorization.

After committing the last human decision, execution checks the current vendor, budget,
quotes, security evidence and all ordered human decisions under a write lock.
Budget reservations are held across failed calls and retries. A named Finance exception
may make the live balance negative. Opening budget snapshots stay unchanged.
POST /requests/{request_id}/retry-execution resumes approved or tool_failure requests
and skips successful calls. A 502 preserves the failed attempt and its audit event.
The mock PO uses PO-{request_id} and approved_by as an ordered list of IDs. Human names
remain in the execution step. No external messages or orders are sent.

The supplied tools recheck vendors from the original CSV. A pending vendor approved in
the application can still be refused by the mock PO endpoint. The application preserves
that failure and never edits the fixture or claims a PO exists without a valid receipt.

## Trap detection

Run the isolated demo from the workspace root with
`backend\.venv\Scripts\python.exe backend\scripts\run_traps.py`.
GET /requests/{request_id} includes trap_alerts in insertion order. GET /audit/{request_id}
includes trap_detected events. Neither parsing nor policy previews persist traps.
No new HTTP route is needed. The isolated demo never touches the development inbox.

Each alert includes evidence and an action. Bypass spans use zero-based character offsets
with exclusive ends. The original text is preserved. Only confirmed fields enter the rules.
Blacklisted vendors trigger one simulated Procurement alert. Failure of that notification
does not unblock a purchase. Pending vendor review remains a human task.

Duplicate matching is scoped to the same requester and an open original. Explicit
follow-ups must identify a single matching open request. For repeated purchases the
vendor, quantity and amount must agree before applying the 0.5 similarity threshold.
Ambiguous matches are never auto-linked. P-10 records the link and P-08 records self-routing.

P-05 uses dated confirmed purchases, matching department and vendor IDs and the kit's
active status list. A linked message cannot inflate the aggregate. The policy engine uses
the total for P-01 and P-02 and the individual amount for P-04 and PO execution.
Each peer has its own inclusive date window. An active unexecuted peer returns to PARSED
through a guarded P-05 revision, then receives a fresh plan. Outstanding old steps become
SUPERSEDED and previously verified quote counts reset for review. Completed history stays
visible. Use request.confirmed_json.plan_start_id to distinguish current steps from history.
Rejections and requests for changes remove that purchase from active peers' totals.
An issued PO is review-only. A blocked purchase is outside the active status set.

## Read-only what-if sandbox

POST /sandbox/evaluate accepts amount (positive whole INR), vendor and department
(exact ID or case-insensitive name), quote_count (default 0) and approver_on_leave
(default false). Unknown references return 422 validation_error with detail.fields.
The endpoint uses the same evaluate_policy function and PolicyResult as confirmation.
workflow_created describes what would happen. No workflow or audit record is saved.
Policy trace entries describe requirements, including P-10, without executing them.

Every call reads a fresh snapshot of live balances, rules, delegation dates and historical
waits in one SQLite transaction with query_only enabled. The connection setting is restored
on success and error. The evaluator runs on detached data after the connection is released.
No identity or request text is supplied, so there is no trap scan or self-approval check.
A line manager cannot be named without requester context. Leave simulation applies to the
first approver, and a false flag still respects recorded leave on the configured demo date.

## Analytics and escalation

GET /analytics/bottlenecks uses a query-only transaction. Rates are fractions. The
historical global.wait_share is total wait divided by total wait plus work, across
all steps. Median case days uses case completion minus creation in calendar days.
Each step type has a distinct case count, median wait and work, the share with
wait strictly above 48 calendar hours and the breach rate over rows with an SLA.
Breach means wait strictly greater than that row's sla_hours. Missing rates are null.
Delivery is external and excluded from the internal median-wait ranking.

For synthetic kit v1 the independent CSV calculation gives 98.0061% waiting and
5.565479 days, versus the blueprint's illustrative 98.7% and 6.1. Finance Head approval
alone has 75 records, 63.437 h median wait, 16.8 minutes median work and 57 of 75
over 48 h, versus example values of 61.8 h, 16 minutes and 58.3%. The source summary
agrees where metrics overlap. No budget verification rows or working-day conversions
are mixed into Finance approvals. Live timings use ready-to-completed duration because
there is no independent start-of-work timestamp. Live queue age starts at initial readiness.
Audit event totals include all past successful reminders and reroutes.

POST /system/escalation-scan accepts optional ISO now (UTC if offset omitted).
The default is the current UTC instant. The override changes actual workflow state.
Use the isolated demo for time travel. This endpoint is for the local demo only.
At 24 calendar hours send one reminder per assignment. After the 48-hour deadline
prefer a valid named delegate of the right scope, then the current owner's manager.
Leave and grants use India calendar dates. A late first scan goes directly to the
new owner. A reroute retains the original owner and starts a new deadline. Never
route back to a prior owner or the requester. When no replacement is available,
flag human review and retain the waiting state. Never create an approval.

Each scan returns failed_notifications, needs_human_review and rerouted details.
Subsequent scans retry undelivered notices while applicable. The outbound route
is always /notify. The local tool ledger uses notify:<SLA key> to keep each message
separate from the one successful purchase notification per request. P-06 audit rows
include the simulated scan time separately from the actual audit insertion time.