# ASSURIX backend

## Final acceptance

See [the frontend handoff](../docs/CONTRACT_CHANGES.md) for API details.

From the `assurix` directory in PowerShell, after installing backend requirements, run

```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests_smoke -q
backend\.venv\Scripts\python.exe backend\scripts\run_all_inbox.py --reset --report
backend\.venv\Scripts\python.exe backend\scripts\run_all_inbox.py --shared --report
backend\.venv\Scripts\python.exe backend\scripts\run_r001.py --isolated
```

Both inbox runs use disposable databases and local mock services. The first writes `backend/expected_outputs.md` and the second writes `backend/shared_outputs.md`. The inbox runner always starts fresh. Its `--reset` never resets the development database.

Run from the `assurix` directory in PowerShell with Python 3.11 or newer.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest tests_smoke -q
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/health and http://127.0.0.1:8000/docs.
Startup creates missing tables. To load the institute-provided fictional Meridian kit from the backend directory,
run `.\.venv\Scripts\python.exe -m app.seed`. See backend/NOTES.md for validation and mapping.
Open /docs to preview parsing, confirm a request, and inspect the workflow, inbox and audit log.
See backend/NOTES.md for the R001 example, approval actions and retry semantics.

## Approval demo

Use PowerShell in backend. To run a disposable HTTP demo without changing the development inbox
or sending any external orders, run this command.

```powershell
.\.venv\Scripts\python.exe scripts\run_r001.py --isolated
```

For the live local app, keep the backend running on 8000 and start the synthetic tools in
a second PowerShell terminal inside backend. This keeps runtime files outside the fixture.

```powershell
$env:MOCK_TOOLS_DB = "meridian_tools.sqlite3"
$env:MOCK_TOOLS_LOG = "meridian_tools_log.jsonl"
.\.venv\Scripts\python.exe -B -m uvicorn mock_server:app --app-dir ..\data\ps2_mock_company\tools --host 127.0.0.1 --port 9000
```

Running scripts/run_r001.py without --isolated consumes R001 and records simulated human
actions in the configured development database. Keep the paired tools database across restarts.

## Trap detection demo

From backend, run `.\.venv\Scripts\python.exe scripts\run_traps.py` for an isolated
demonstration of all six traps. The script uses a temporary inbox and mock tools log.
Inspect alerts on GET /requests/{request_id} and their evidence on GET /audit/{request_id}.

## What-if sandbox

With the backend running, open http://127.0.0.1:8000/docs and choose POST /sandbox/evaluate.
Try the following body or run `.\.venv\Scripts\python.exe scripts\run_sandbox.py` from backend.

```json
{
  "amount": 620000,
  "vendor": "TechNova Systems",
  "department": "Engineering",
  "quote_count": 2,
  "approver_on_leave": false
}
```

The preview returns the policy trace, approval chain, quote shortfall, vendor and budget
status, security review requirement and synthetic wait estimates. It never submits a purchase.

## Analytics and escalation

Read http://127.0.0.1:8000/analytics/bottlenecks for historical and live metrics.
From backend run `.\.venv\Scripts\python.exe scripts\run_analytics.py` to test a reminder
and escalation on disposable local servers. This demo leaves the development inbox alone.

POST /system/escalation-scan runs one scan against the active database. It can change
assignments and notify the local mock service. Use the optional now query parameter
only to simulate time. No background timer is installed. See backend/NOTES.md.