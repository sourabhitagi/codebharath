# ASSURIX Frontend

AI procurement workflow platform — "Where intent goes to wait — and finally gets done."
AI reads and explains. Rules decide. Humans approve. The workflow engine executes.

Team CB26-009 · CodeBharat 2026 · PS2 "The Unseen Machinery".
This folder becomes `frontend/` in the `assurix` monorepo.

## Prerequisites

- Node.js 18+ and npm

## Setup & run

```bash
npm install
npm run dev
```

Open http://localhost:5173

## Build

```bash
npm run build
npm run preview
```

## How it connects to the backend

- Frontend: http://localhost:5173 (fixed, `strictPort`)
- Backend FastAPI: http://localhost:8000
- Vite proxies `/api/*` to `http://localhost:8000/*` (prefix stripped), so no CORS setup is needed.
- Mock tools run on :9000 — the frontend never calls them directly.
- API base URL comes from `VITE_API_BASE_URL` (see `.env.example`, default `/api`).
- Every network call lives in `src/api/`. Each function tries the real backend
  first and falls back to `src/mock/` data if it is unreachable, so the UI
  works before the backend is ready. Set `USE_MOCK` in `src/api/client.js`
  to force mock mode.
- The frontend contains no policy thresholds or approval logic — it only
  displays what the API returns. (Mock-mode policy simulation lives in
  `src/mock/engine.js`, standing in for the backend until it lands.)
- Backend errors use `{ error, message, missing_fields }`.

## Folder structure

```
src/
  pages/       Landing, Inbox, Confirmation, Timeline, ApprovalInbox, Sandbox, Analytics
  components/  Navbar, Footer, TimelineStep, PolicyTrace, TrapAlert, ApprovalCard, sections/
  api/         client.js + requests.js, approvals.js, sandbox.js, analytics.js
  mock/        mock kit data + engine, used only when the backend is unreachable
  App.jsx, main.jsx, index.css
```

## Demo flow

1. Landing: scroll the pinned workflow story, traps, sandbox and analytics.
2. Launch Demo → Inbox → select R001 → Analyse → Confirm fields.
3. Timeline: switch role to Aditi Kulkarni (mark quotes received), Meera Shah (budget check), then
   Ms Fernandes (approve) — mock PO executes, audit seals.
4. Try R009+R010 (split trap), R005 (blacklisted), R014/R015/R031 (intent branches).
5. Sandbox: drag ₹24,000 → ₹6,20,000 and watch the approver chain grow.

Fictional Meridian Components starter-kit data only. No real organisational data.
