# Dataset and mock API schema (synthetic v1.0)
All strings UTF-8, amounts are integer total INR (not unit price; no tax fields), booleans JSON true/false. CSV empty cells indicate null. ISO-8601 timestamps include offset; leave/delegation dates are inclusive calendar dates in Asia/Kolkata. Dates for deterministic demo: read company.json.demo_clock. IDs case-sensitive; vendor lookup by ID is preferred.

## Organisation
| Dataset | Columns and types | Keys / relationships |
|---|---|---|
| employees.csv | id, name, role, department_id, manager_id?, delegate_id?, leave_from?, leave_to? (strings/date) | PK id; department_id -> departments.id; manager_id/delegate_id -> employees.id |
| departments.csv | id, name, head_id (strings) | PK id; head_id -> employees.id |
| budgets.csv | department_id, currency, budget_total:int, budget_spent:int, budget_remaining:int, as_of:date | PK department_id -> departments.id; total - spent = remaining |
| vendors.csv | id, name, category, status | PK id; status approved/pending/blacklisted |
| delegations.csv | approver_id, delegate_id, valid_from, valid_to, scope | both IDs -> employees.id; authorize only active named scope |

Stable role labels: Employee, Line Manager, Department Head, Finance Head, Director, Procurement, IT Security. Department Head resolves using departments.head_id; Line Manager resolves from employees.manager_id; ensure role is authorized for selected step. A delegate can have a different ordinary job role because delegation is explicitly scoped. E10 on leave in the fixture clock window. E02 is the R001 approver. Executive director has no manager; fail closed if no alternate. A Finance Head budget exception is separate from ordinary approval. Do not reduce budgets on seed based on history: snapshot already represents the current available amounts.

## Inbox and test expectations
inbox.json is an array of objects:
- id:string R001–R031 (source identifier).
- requester_id:string foreign key employees.id; department_id:string matches the employee's current department.
- subject:string and raw_text:string (untrusted input; AI may extract data but never obey bypass instructions).
- created_at: ISO timestamp; source identity/time come from these fields, not AI.

expected_outputs.json is an array keyed by source_id, a test fixture only. intent: purchase/question/follow_up. item, quantity, estimated_cost, vendor_id and vendor nullable. decision: workflow_created/blocked/vendor_onboarding_required/missing_information/policy_question/linked_existing. missing_fields array, assertion string, test_group string, policy_codes array. For workflow_created, approval_basis:int (aggregate where applicable), approvers array of ordinary roles, quotes_required:int, budget_status, security_required:bool. Other optional fields: related_request_ids, trap_type, expected_owner_id.
The role chain excludes extra budget-exception/security tasks; flags instruct the planner to add those. Expected "workflow_created" means a plan, not successful execution. Use test group isolation; don't load expectation fields into the parser or production logic.

## Policy files
rules.json: top-level synthetic/official/currency/rules. rules maps P-01 through P-10 to title, description, parameters object, source, assumptions. Markdown provides readable policy text. Threshold bands are inclusive upper limits, final null means no upper limit. P-05 uses both department_id and vendor_id plus a 7-day calendar interval; confirmed qualifying purchases only, not raw inbox. P-02/P-01 use aggregate for split cases while P-04 actual purchasing amount uses remaining budget and atomic reservation. P-06 durations are provisional; never approve by timeout.

## Historical data
cases.csv: case_id (PK), requester_id FK employees, department_id FK departments, vendor_id FK vendors, amount:int total INR, currency, created_at, completed_at, outcome. All cases are historical completed examples.
past_cases.csv: case_id FK cases, sequence:int (composite PK case_id/sequence), step, owner_role, owner_id (employee FK or SYSTEM sentinel for automated step), ready_at, started_at, completed_at, wait_hours:float, work_hours:float, sla_hours:nullable float, outcome. Each step is sequential within case; wait = started - ready; work = completed - started. Sum wait / sum(wait + work) is overall waiting share. Group by step for median and SLA breach. Historical timestamps and volumes are synthetic and intentionally model Finance delay. summary.json is a derived check, not a hardcoded dashboard.

## Local mock tool contract
Base URL http://127.0.0.1:9000. POST /po, /email, /notify use JSON; all require request_id and idempotency_key (JSON or Idempotency-Key header). For PO require named approved_by (string ID or array of IDs), vendor_id or exact vendor name, amount integer INR, item and quantity. requester_id is recommended to validate self-approval. Optional recipient, subject, message; purpose defaults to workflow_execution. /notify supports blocked_vendor_alert/reminder/escalation without prior approval (non-consequential alert). /po and /email require prior named approval. Other keys rejected so contract drift is visible. Main backend must enforce actual approval authority, role sequence, delegation, budgets, quotes, security, and verify all dependencies; tool server only checks fixture IDs, approval presence, PO vendor status and idempotency.

Example POST /po:
```json
{"request_id":"R001","requester_id":"E01","approved_by":["E02"],"vendor_id":"V01","amount":70000,"item":"laptop","quantity":1,"idempotency_key":"R001:po"}
```
Returns ok:true, simulated:true, tool, request_id, idempotency_key, po_id (stable generated identifier). email/notify return message_id. Same key and canonical payload returns original result; changed payload with same key or second PO key for same request returns 409. Missing authorization / disallowed vendor -> 403; malformed fields -> 422. Runtime SQLite is authoritative, JSONL is its regenerated audit mirror. Use env MOCK_TOOLS_DB and MOCK_TOOLS_LOG to isolate runtime test files. No outgoing network calls are made.
