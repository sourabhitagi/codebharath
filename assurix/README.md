# ASSURIX — CodeBharat 2026, PS2, Team CB26-009

**The Unseen Machinery: Where Intent Goes to Wait**

One complete procurement workflow for fictional Meridian Components Pvt Ltd:
an email-style request is understood, checked against policies P-01 to P-10,
routed for named human approvals, executed through mock tools, and recorded
with its policy reason at every step.

> AI reads and explains. Rules decide. Humans approve. The engine executes.

Plus two standout features: **cross-request trap detection** and a
**what-if policy sandbox** (same policy engine, no database writes).

## The four parts

| Folder | Owner | What lives there |
|---|---|---|
| `ai/` | Sourabh | Intent + field extraction, fallback parser, policy RAG, explainer |
| `backend/` | Kiran | FastAPI APIs, policy rule engine, workflow engine, SQLite, mock-tool calls, sandbox API |
| `frontend/` | Shrihari | React + Vite + Tailwind screens: Inbox, Confirmation, Timeline, Approval Inbox, Sandbox, Analytics |
| `tests/` | Vikas | Workflow design, trap rules, analytics, expected outputs, demo cases, tests |
| `data/` | Shared | Mock-company kit, unchanged and read-only |
| `docs/` | Shared | PRD, Architecture & Workflow Blueprint, contract changes |

Ownership is by folder inside one monorepo, so parallel work stays parallel
and merge conflicts stay small. Edit mainly your own folder.

## How the parts connect

```
frontend :5173  ->  backend FastAPI :8000  ->  ai/ functions (imported, not a server)
                                         ->  SQLite (runtime source of truth)
                                         ->  mock tools :9000 (notify / email / PO)
data/ps2_mock_company/  ->  seed  ->  SQLite   (seed once, then SQLite rules)
```

Boundary in one line: **frontend asks, AI understands, backend decides and
executes, data supplies the mock company, tests prove it.**
The LLM never writes workflow state, approves money, invents a policy, or
calls the PO tool.

## Ports

| Service | Address |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| Mock tools | http://localhost:9000 (`/notify`, `/email`, `/po`) |

## Branches

| Branch | Owner / folder |
|---|---|
| `main` | Always runnable. Nobody pushes broken code to main |
| `sourabh-ai` | Sourabh — `ai/` |
| `kiran-backend` | Kiran — `backend/` |
| `shrihari-frontend` | Shrihari — `frontend/` |
| `vikas-tests` | Vikas — `tests/` |

Rules: pull `main` before starting; small commits that each leave the code
runnable; merge only when your part runs. **Nobody changes a shared JSON
contract alone** — update `docs/` first, tell the owner on the other side,
then change code.

Never commit: `.env` or any real API key (only blank `.env.example`),
SQLite database files, `tools_log.jsonl`, `node_modules/`, `__pycache__/`,
build outputs.

## Offline rule

No LLM key or no internet must not stop the demo: the fallback parser in
`ai/` extracts the same JSON schema, and policy, approvals, traps, sandbox
and mock tools are all local.
