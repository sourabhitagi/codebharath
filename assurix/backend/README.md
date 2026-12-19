# backend/ — Kiran

FastAPI on http://localhost:8000. Owns APIs, the deterministic policy rule
engine (`evaluate_policy()`, P-01 to P-10), workflow state machine,
approvals with delegate/escalation routing, audit log, seed loading, and
mock-tool calls. Imports `ai/` as normal Python functions — AI is not a
separate server.

Planned structure:

```
backend/
  requirements.txt
  app/
    main.py          FastAPI entry point
    routes/          requests, approvals, sandbox, analytics
    services/        policy_engine, workflow_engine, trap_detector, approvals, audit
    models.py        database tables
    seed.py          loads mock kit into SQLite (idempotent)
    tools_client.py  calls mock tools on :9000
```

Key contracts (full list in the blueprint, section 10):
`POST /requests/parse`, `POST /requests`, `GET /requests/{id}`,
`POST /steps/{id}/approve|reject|request-changes`,
`POST /sandbox/evaluate` (read-only, writes nothing),
`GET /analytics/bottlenecks`. Every error returns a stable code and a
human-readable message; the frontend never parses raw exception text.

PO release needs a named human (`approved_by`) — the mock PO tool itself
refuses a PO without one. Double-approving must not create two POs.
