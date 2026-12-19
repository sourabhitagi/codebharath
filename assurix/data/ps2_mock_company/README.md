# ASSURIX — PS2 synthetic mock-company kit v1.0

**NOT the official Code Bharat dataset.** Standalone fictional test data derived from the team's `assurix-architecture-workflow.pdf` (especially pages 5–12, 14–19). All amounts, records, names (including names taken from the demo example), timing measurements and policy implementation choices are synthetic. Do not claim organizer endorsement or present generated timings as observed performance. Replace this fixture when the official data becomes available.

## Quick integration (Windows / VS Code)
1. Extract the ZIP; copy the single `ps2_mock_company` directory into your existing repo under `data/`.
2. Open `data/ps2_mock_company/README.md` and `SCHEMA.md` in the coding agent first.
3. From the kit directory, run `python validate.py`. No extra dependencies.
4. In your backend seed loader, read org CSVs, policies, inbox, and historical files. Map by stable IDs, preserve null/empty values, and upsert without resetting live budgets or history. Never seed expected_outputs as runtime data.
5. Use the fixture clock 2026-12-20T10:00:00+05:30 for deterministic leave/SLA demos; otherwise use configurable real UTC clock and adjust fixtures deliberately. Do not let LLM select requester identity or policy thresholds.
6. For the mock tools service, open a second terminal in the kit:
   ```powershell
   cd tools
   python -m pip install -r requirements.txt
   python mock_server.py
   ```
   API: http://127.0.0.1:9000/docs — health: http://127.0.0.1:9000/health.
7. Run mock tool tests in tools: `python -m unittest -v test_mock_server.py`.

No main ASSURIX backend is included. The mock server simulates local operations only; it never sends real emails, notifications, orders or payments. Its actor IDs are demo values, not authenticated identities; your backend must validate actual named approval, quote/budget/security completion, and authorization before invoking it. Keep localhost-only.

## File inventory

- org/company.json: synthetic provenance, demo clock, currency.
- org/employees.csv: 18 users, hierarchy, leave, delegation references.
- org/departments.csv, budgets.csv: 7 departments, their heads and budget snapshots.
- org/vendors.csv: 10 vendors, approved/pending/blacklisted.
- org/delegations.csv: 4 named, scoped and time-bounded authorizations.
- policies/P-01.md through P-10.md: provisional policy text for retrieval.
- policies/rules.json: typed deterministic parameters and explicit assumptions.
- requests/inbox.json: 31 independent source messages; IDs R001–R031.
- requests/expected_outputs.json: corresponding expected decisions and test assertions (not runtime input).
- history/cases.csv: 300 historical cases.
- history/past_cases.csv: 2,475 sequential historical steps (75 × 7, 150 × 8, 75 × 10).
- history/summary.json: descriptive statistics calculated from synthetic rows.
- tools/mock_server.py: standalone FastAPI with /po, /email, /notify and /health.
- tools/test_mock_server.py: smoke and guard tests.
- validate.py: referential integrity and policy boundary checks.
- SCHEMA.md: field types, relationships, tool contract.
- VALIDATION.txt: actual validation results.

## Required demo scenarios

- R001: E01 Rohan Desai; 70,000 INR laptop, TechNova (V01), Engineering D01 has 380,000 remaining; two quotes, E02 Ms Fernandes department-head approval, then tools, receipt and closure.
- R005: blacklisted Apex IT Traders, block PO and notify Procurement.
- R009 then R010: distinct Engineering requesters, same OfficeWorks vendor, 22,000 each; aggregate 44,000 INR, switch from Line Manager to Department Head, replan prior active purchase and retain audit.
- R011: sensitive software; IT Security before approval.
- R014: policy question, retrieve P-01; no workflow.
- R015: no amount; return missing_information, no guessed money.
- R031: follow-up on open R001; link to existing request, no duplicate.

Additional cases test exact thresholds, missing quantity/vendor, urgency, duplicate R025, delegation, self-approval, corrections, rejection and budget exceptions. Run each case on a fresh database unless its test_group explicitly requires preceding source cases. The full inbox is source material, NOT a set of already-confirmed purchases. Do not aggregate all 31 raw inbox messages at seed time. For R025 and R031 first submit R001 and leave it open. For split test submit R009 then R010. Use a fresh runtime database and fresh mocked tool database per independent integration test; do not reuse tool idempotency keys across unrelated test runs.

SLA (24h reminder / 48h escalation calendar hours), no minimum quotes at or below 50,000 INR, Finance Head budget-exception authorization, precise delegation scope, and generated history are provisional choices, not authoritative organizer requirements.
