# ASSURIX integration map (2026-12-20)

One application, four contributions preserved. Nothing was redesigned;
integration happened at the contract boundaries.

| Owner | Folder | Integrated as |
|---|---|---|
| Sourabh | `ai/` | Imported by `backend/app/ai_adapter.py` only. Intent, extraction, fallback parser, policy RAG, duplicate matching, explainer. |
| Kiran | `backend/` | FastAPI :8000, policy engine, workflow/state machine, SQLite, trap detector, sandbox, analytics, mock-tool client. |
| Shrihari | `frontend/` | React :5173, landing unchanged, Inbox/Confirmation/Timeline/Approval Inbox/Sandbox/Analytics. |
| Vikas | `tests/`, `docs/` | Workflow/trap/analytics specification and tests; `scripts/integration_check.py` now exercises the real backend end to end. |
| Shared | `data/` | Synthetic mock-company kit, read-only seed source; mock tools :9000. |

## Data flow

```
frontend :5173 --/api proxy--> backend :8000 --> ai/ (imported functions)
                                            --> SQLite (seeded from data/)
                                            --> mock tools :9000 (notify/email/po)
```

AI suggests fields; the human confirms; deterministic policy rules decide;
named humans approve; only then does the backend execute mock tools and
write the audit history. Sandbox reuses the same policy engine, read-only.

## Adapters added (smallest necessary, no rewrites)

- `frontend/src/api/adapter.js` — translates backend detail/step/policy/
  trap/audit/tool-call shapes into the shapes the existing screens render;
  maps employee IDs to names and step keys to numeric step IDs.
- `frontend/src/api/{requests,approvals,sandbox,analytics}.js` — send the
  backend's real payloads (`source_id`/`raw_text`, `actor_id`,
  `data.quotes_received`, `/requestchanges`, sandbox `quote_count`/
  `approver_on_leave`) and normalize responses. Mock fallback remains only
  for when the backend is unreachable.
- `frontend/src/mock/data.js` — reference data (vendors, budgets, roles,
  demo presets) aligned to the seeded backend kit.
- `backend/app/ai_adapter.py` — bridges Sourabh's wider AI schema to the
  backend schema (extra intents, integral floats, `urgent_reason`),
  passes the real query + DB policies to `search_policies`, and calls the
  actual `explain_decision` / `find_duplicate_or_followup` functions.
- `backend/app/services/trap_detector.py` — an explicit follow-up
  reference (R031 -> R001) links even after the original completed.

## Run everything (Windows PowerShell, from `assurix/`)

```powershell
# one-time setup
cd backend; python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.seed
cd ..\frontend; npm install; cd ..
.\scripts\run-all.ps1
```

Then open http://localhost:5173 (backend http://127.0.0.1:8000/docs,
mock tools :9000). `run-all.ps1` starts mock tools and backend in
background jobs and the frontend in the foreground; Ctrl+C stops the
frontend, then run `Get-Job | Stop-Job; Get-Job | Remove-Job`.

Manual alternative — three terminals from `assurix/`:

```powershell
# 1 mock tools
cd backend; $env:MOCK_TOOLS_DB="mock_tools.sqlite3"; $env:MOCK_TOOLS_LOG="tools_log.jsonl"
.\.venv\Scripts\python.exe -B -m uvicorn mock_server:app --app-dir ..\data\ps2_mock_company\tools --host 127.0.0.1 --port 9000
# 2 backend
cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 3 frontend
cd frontend; npm run dev
```

Reset the demo database (discards workflows): stop backend, then
`cd backend; .\.venv\Scripts\python.exe -m app.seed --reset` and delete
`mock_tools.sqlite3` / `tools_log.jsonl` in `backend/`.

## Environment

No key is required: without `LLM_API_KEY` the offline fallback parser
runs and the full demo works. Optional LLM: copy `backend/.env.example`
to `backend/.env` and set `LLM_API_KEY`, `LLM_BASE_URL`
(OpenAI-compatible; Gemini: `https://generativelanguage.googleapis.com/v1beta/openai`)
and `LLM_MODEL`. Never commit `.env`.

## Verify

```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests_smoke -q
python -m unittest discover -s ai/tests
python -m unittest discover -s tests
# with tools+backend running on a freshly seeded DB:
backend\.venv\Scripts\python.exe scripts\integration_check.py
cd frontend; npm run build
```

## Simple demo (/demo)
Launch Demo opens `/demo`: Employee (scenario launcher + submit form),
Approver (Approve / Reject / Request More Information, +1/+3 day
escalation simulation, duplicate-approval test), Admin (counts, recent
requests, department budgets). One workflow visualisation with plain
statuses and explanations; full audit history expandable. Old screens
remain at /inbox, /approvals, /sandbox, /analytics.
