# frontend/ — Shrihari

React + Vite + Tailwind, running on http://localhost:5173.
Only calls backend APIs. Contains **no policy thresholds** and makes **no
approval decision** — the backend decides, the frontend displays and asks.

Planned structure:

```
frontend/
  package.json
  vite.config.js
  index.html
  src/
    App.jsx
    main.jsx
    index.css
    pages/       Inbox, Confirmation, Timeline, ApprovalInbox, Sandbox, Analytics
    components/  TimelineStep, PolicyTrace, TrapAlert, ApprovalCard
    api/         backend API calls only
```

Every screen needs: loading state, empty state, API error state, and
disabled buttons while an action is submitting. Role switching is a demo
control; the backend still validates actor and step ownership.

Run: `npm install` once, then `npm run dev`.
