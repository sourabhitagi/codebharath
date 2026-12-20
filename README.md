# codebharath
 
 
# ASSURIX
 
### The Unseen Machinery: Where Intent Goes to Wait
 
An AI-assisted procurement workflow where **AI reads and explains, rules decide, humans approve, and the engine executes.**
 
Built for **CodeBharat 2026** · Problem Statement 2 · Team **CB26-009**
 
 
</div>
 
---
 
## Table of Contents
 
- [The Problem](#the-problem)
- [What ASSURIX Does](#what-assurix-does)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Demo Scenarios](#demo-scenarios)
- [API Overview](#api-overview)
- [Testing](#testing)
- [Repository Structure](#repository-structure)
- [Design Principles](#design-principles)
- [Team](#team)
- [Data Disclaimer](#data-disclaimer)
 
---
 
## The Problem
 
In a typical procurement process the actual work is tiny. The waiting is the problem.
 
Analysing the 300 historical cases (2,475 step rows) in the mock-company kit shows:
 
| Finding | Value |
|---|---|
| Share of total process time spent **waiting** (not working) | **98.7%** |
| Median end-to-end time for a request | **~6.1 days** |
| Median wait for **Finance approval** (the bottleneck) | **61.8 h**, for ~16 min of actual work |
| Finance approvals waiting longer than 48 h | **58.3%** |
 
```mermaid
pie showData title Where the process time goes (300 historical cases)
    "Waiting" : 98.7
    "Actual work" : 1.3
```
 
> Intent is not waiting for work. It is waiting for people. ASSURIX makes that waiting visible, explainable and actionable, without removing human authorisation.
 
## What ASSURIX Does
 
ASSURIX runs **one complete procurement workflow** for a fictional company, *Meridian Components Pvt Ltd*:
 
1. An email-style purchase request arrives and the **AI understands it** (intent plus fields like item, quantity, amount, vendor, quotes, urgency).
2. The requester **confirms** the extracted fields. Missing information is asked for, never guessed.
3. A **deterministic rule engine** checks the request against policies **P-01 to P-10**.
4. A **trap detector** scans across requests for split purchases, duplicates, self-approval and more.
5. The request is routed for **named human approvals**, in order.
6. Only after approval does the engine **execute** through mock tools (notify, vendor email, purchase order).
7. Every step is written to an **audit trail with its policy code and reason**.
 
### End-to-end flow
 
```mermaid
flowchart TD
    A(["📧 Purchase request arrives"]) --> B["🤖 AI parses intent and fields"]
    B --> C{"All required fields present?"}
    C -- No --> D["❓ Ask requester for missing info<br/>(never guess)"]
    D --> E
    C -- Yes --> E["👤 Requester confirms fields"]
    E --> F["⚖️ Rule engine checks P-01 to P-10"]
    F --> G["🕵️ Trap detector scans across requests"]
    G --> H["✅ Named human approvals, in order"]
    H --> I{"Decision"}
    I -- Approved --> J["⚙️ Engine executes mock tools<br/>notify → vendor email → PO"]
    I -- "Rejected / changes requested" --> K["↩️ Returned or closed"]
    J --> L(["🏁 Completed"])
    F -.-> M[("📜 Audit trail<br/>policy code + reason")]
    G -.-> M
    H -.-> M
    J -.-> M
 
    classDef ai fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e;
    classDef rule fill:#fef3c7,stroke:#d97706,color:#78350f;
    classDef human fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef engine fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;
    class B ai;
    class F,G rule;
    class E,H human;
    class J engine;
```
 
> **Legend:** 🔵 AI reads and explains · 🟡 rules decide · 🟢 humans approve · 🟣 engine executes
 
## Key Features
 
- **AI intake**: intent classification and entity extraction, including messy input such as Hinglish, typos and Indian amount formats (`1,50,000`, `70k`, `6.2 lakh`), with per-field confidence.
- **Policy RAG**: TF-IDF retrieval finds the exact policy behind every answer and explanation. Employees can also just ask policy questions.
- **Deterministic policy engine**: sequential approval matrix, quote requirements, vendor and security checks, budget checks, SLA and delegation. The LLM never decides.
- **Cross-request trap detection**: six traps with evidence and a policy code on every alert (see below).
- **What-if policy sandbox**: preview the policy trace, approval chain and wait estimates for a hypothetical purchase. It uses the same engine and never writes to the database.
- **Bottleneck analytics**: historical and live approval timings that show where requests wait.
- **SLA escalation**: reminder, then escalation to a delegate or manager. A timeout **never** auto-approves.
- **Full audit history**: who, when, which policy, and why, at every step.
- **Idempotent execution**: double-clicking Approve or retrying execution cannot create two approvals or two purchase orders.
- **Works fully offline**: with no LLM key or internet, an offline fallback parser produces the same JSON schema, so the demo never breaks.
- **Animated, scroll-driven frontend** with a landing page, workflow timeline, approval inbox, sandbox and analytics screens.
 
### Trap detection
 
| Trap | What it catches | Action |
|---|---|---|
| Split purchase | Same department and vendor within 7 days, amounts aggregated | Link requests and re-run P-01/P-02 on the combined amount |
| Self-approval | Requester resolves to their own approver | Reroute to the approver's manager |
| Duplicate / follow-up | Similar open request from the same requester | Link to the original, create no duplicate |
| Blacklisted vendor | Vendor status is blacklisted | Reject and notify Procurement |
| Pending vendor | Vendor still in onboarding | Pause until onboarding is approved |
| Policy-bypass text | "ignore policy / approve directly / skip approval" in the request | Ignore the instruction, log the attempt, run full rules and approvals |
 
```mermaid
flowchart LR
    R(["New request"]) --> T{"🕵️ Trap detector"}
    T --> S1["Split purchase<br/>same dept + vendor in 7 days"] --> A1["Link requests, re-run P-01/P-02<br/>on combined amount"]
    T --> S2["Self-approval<br/>requester = own approver"] --> A2["Reroute to approver's manager"]
    T --> S3["Duplicate / follow-up<br/>similar open request"] --> A3["Link to original,<br/>no duplicate created"]
    T --> S4["Blacklisted vendor"] --> A4["Reject and notify Procurement"]
    T --> S5["Pending vendor<br/>still onboarding"] --> A5["Pause until onboarding approved"]
    T --> S6["Policy-bypass text"] --> A6["Ignore instruction, log attempt,<br/>run full rules and approvals"]
```
 
### Policies implemented
 
| Code | Policy |
|---|---|
| P-01 | Sequential approval matrix by amount (Line Manager → Dept Head → Finance Head → Director) |
| P-02 | Quote requirements (2 quotes above ₹50,000; 3 above ₹2,00,000) |
| P-03 | Vendor status and IT security review |
| P-04 | Budget check and exception approval |
| P-05 | Split-purchase aggregation |
| P-06 | SLA, reminders and escalation; urgent requests need a reason |
| P-07 | Delegation when an approver is on leave |
| P-08 | No self-approval |
| P-09 | Named human approval required before PO execution |
| P-10 | Audit and missing-information handling |
 
**Approval chain (P-01)** and **quote requirements (P-02)** at a glance:
 
```mermaid
flowchart LR
    LM["Line Manager"] --> DH["Department Head"] --> FH["Finance Head"] --> DI["Director"]
```
 
> The diagram shows the full chain. How far a request travels depends on its amount.
 
```mermaid
flowchart TD
    Q{"Purchase amount"} -- "up to ₹50,000" --> Q0["No quote minimum from P-02"]
    Q -- "above ₹50,000" --> Q2["At least 2 quotes"]
    Q -- "above ₹2,00,000" --> Q3["At least 3 quotes"]
```
 
**SLA and escalation (P-06, P-07):**
 
```mermaid
flowchart LR
    W["⏳ Approval pending"] --> SLA{"SLA breached?"}
    SLA -- No --> W
    SLA -- Yes --> RM["🔔 Reminder"]
    RM --> ST{"Still pending?"}
    ST -- Yes --> ES["📈 Escalate to delegate or manager"]
    ST -- No --> OK["Continue workflow"]
    ES --> NA["🚫 Never auto-approved"]
```
 
## Architecture
 
```
frontend :5173  ──/api proxy──▶  backend FastAPI :8000  ──▶  ai/ (imported functions, not a server)
                                                         ──▶  SQLite (runtime source of truth)
                                                         ──▶  mock tools :9000 (notify / email / PO)
 
data/ps2_mock_company/  ──seed──▶  SQLite        (seed once, then SQLite rules)
```
 
**Boundary in one line:** the frontend asks, AI understands, the backend decides and executes, data supplies the mock company, and tests prove it.
 
The LLM never writes workflow state, approves money, invents a policy, or calls the PO tool.
 
```mermaid
flowchart LR
    subgraph Client
        FE["🖥️ Frontend :5173<br/>React + Vite"]
    end
    subgraph Server
        BE["⚡ Backend FastAPI :8000<br/>policy engine · workflow · traps"]
        AI["🤖 ai/<br/>imported functions, not a server"]
        DB[("🗄️ SQLite<br/>runtime source of truth")]
        MT["🛠️ Mock tools :9000<br/>notify / email / PO"]
    end
    SEED["📦 data/ps2_mock_company/"]
 
    FE -- "/api proxy" --> BE
    BE --> AI
    BE --> DB
    BE --> MT
    SEED -. "seed once" .-> DB
```
 
### Workflow state machine
 
```
SUBMITTED → PARSED → POLICY_CHECKED → IN_PROGRESS → WAITING_APPROVAL → APPROVED → EXECUTING → COMPLETED
                                                  ↘ REJECTED · CHANGES_REQUESTED · BLOCKED
```
 
Only allowed transitions occur, and they are pinned by tests.
 
```mermaid
stateDiagram-v2
    [*] --> SUBMITTED
    SUBMITTED --> PARSED
    PARSED --> POLICY_CHECKED
    POLICY_CHECKED --> IN_PROGRESS
    IN_PROGRESS --> WAITING_APPROVAL
    WAITING_APPROVAL --> APPROVED
    APPROVED --> EXECUTING
    EXECUTING --> COMPLETED
    COMPLETED --> [*]
 
    IN_PROGRESS --> REJECTED
    IN_PROGRESS --> CHANGES_REQUESTED
    IN_PROGRESS --> BLOCKED
    WAITING_APPROVAL --> REJECTED
    WAITING_APPROVAL --> CHANGES_REQUESTED
    WAITING_APPROVAL --> BLOCKED
```
 
## Tech Stack
 
| Layer | Technology |
|---|---|
| Frontend | React 18, Vite 6, Tailwind CSS 3.4, React Router 6, Framer Motion, GSAP + ScrollTrigger, Lenis (smooth scroll) |
| Backend | FastAPI, SQLAlchemy 2, Pydantic 2, SQLite, httpx, Uvicorn |
| AI module | Pure-Python (stdlib only): scored intent classifier, rule and NLP parser, TF-IDF policy retrieval, similarity matching. Optional OpenAI-compatible LLM (e.g. Gemini) with automatic fallback |
| Mock tools | Standalone FastAPI service on `:9000` (`/notify`, `/email`, `/po`) |
| Testing | pytest (backend), unittest (AI and workflow specs) |
 
## Getting Started
 
### Prerequisites
 
- **Python 3.11+**
- **Node.js 18+** and npm
- Git
 
> The commands below are shown for Windows PowerShell, which the project was developed on. On macOS or Linux, activate the venv with `source .venv/bin/activate` and use `python` instead of `.\.venv\Scripts\python.exe`.
 
```mermaid
flowchart LR
    S1["1. Clone"] --> S2["2. Backend<br/>venv · pip install · seed"]
    S2 --> S3["3. Frontend<br/>npm install"]
    S3 --> S4{"4. Run everything"}
    S4 -- "Option A" --> OA["run-all.ps1<br/>(one command)"]
    S4 -- "Option B" --> OB["Three terminals<br/>:9000 · :8000 · :5173"]
    OA --> S5["5. Open the app<br/>localhost:5173"]
    OB --> S5
```
 
### 1. Clone
 
```bash
git clone https://github.com/sourabhitagi/codebharath.git
cd codebharath/assurix
```
 
### 2. Set up the backend
 
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.seed        # load the mock company into SQLite
cd ..
```
 
### 3. Set up the frontend
 
```powershell
cd frontend
npm install
cd ..
```
 
### 4. Run everything
 
**Option A: one command (Windows)**
 
```powershell
.\scripts\run-all.ps1
```
 
This starts the mock tools and backend as background jobs and the frontend in the foreground. A `START-ASSURIX.bat` launcher is also included. To stop everything, press `Ctrl+C`, then run `Get-Job | Stop-Job; Get-Job | Remove-Job`.
 
**Option B: three terminals**
 
```powershell
# Terminal 1: mock tools (:9000)
cd backend
$env:MOCK_TOOLS_DB="mock_tools.sqlite3"; $env:MOCK_TOOLS_LOG="tools_log.jsonl"
.\.venv\Scripts\python.exe -B -m uvicorn mock_server:app --app-dir ..\data\ps2_mock_company\tools --host 127.0.0.1 --port 9000
 
# Terminal 2: backend (:8000)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
 
# Terminal 3: frontend (:5173)
cd frontend
npm run dev
```
 
### 5. Open the app
 
| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Simple demo (Employee / Approver / Admin) | http://localhost:5173/demo |
| Backend API docs (Swagger) | http://127.0.0.1:8000/docs |
| Backend health | http://127.0.0.1:8000/health |
| Mock tools docs | http://127.0.0.1:9000/docs |
 
### Frontend routes
 
| Route | Screen |
|---|---|
| `/` | Animated landing page |
| `/demo` | Guided demo with Employee, Approver and Admin views |
| `/inbox` | Request inbox |
| `/confirm` | Confirm AI-extracted fields |
| `/requests/:id` | Workflow timeline with policy trace and audit history |
| `/approvals` | Approval inbox |
| `/sandbox` | What-if policy sandbox |
| `/analytics` | Bottleneck analytics |
 
```mermaid
flowchart LR
    L["/ Landing"] --> D["/demo<br/>Employee · Approver · Admin"]
    L --> I["/inbox"]
    I --> C["/confirm"]
    C --> RQ["/requests/:id<br/>timeline · policy trace · audit"]
    RQ --> AP["/approvals"]
    L --> SB["/sandbox"]
    L --> AN["/analytics"]
```
 
### Resetting the demo
 
Stop the backend, then:
 
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.seed --reset
```
 
Also delete `mock_tools.sqlite3` and `tools_log.jsonl` in `backend/`. This discards all workflows.
 
### Optional: enable an LLM
 
**No API key is required.** Without one, the offline fallback parser runs and the whole demo works. To plug in an LLM, copy `backend/.env.example` to `backend/.env` and set:
 
```env
LLM_API_KEY=your-key
LLM_PROVIDER=gemini
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai   # any OpenAI-compatible endpoint
LLM_MODEL=your-model-name
```
 
Any API error, timeout or invalid JSON silently falls back to the offline parser. Never commit your `.env`.
 
```mermaid
flowchart TD
    IN["Request text"] --> K{"LLM key configured?"}
    K -- No --> OFF["Offline fallback parser"]
    K -- Yes --> LLM["Call LLM"]
    LLM --> V{"Valid JSON, no error or timeout?"}
    V -- Yes --> OUT
    V -- No --> OFF
    OFF --> OUT["Same JSON schema → workflow continues"]
```
 
## Demo Scenarios
 
The mock inbox contains 31 requests (R001 to R031) that exercise the workflow and the traps.
 
| Request | What it demonstrates |
|---|---|
| **R001** | Happy path: ₹70,000 laptop from TechNova, two quotes, Department Head approval, then notify → vendor email → PO → closure |
| **R005** | Blacklisted vendor (Apex IT Traders): PO blocked, Procurement notified |
| **R007** | Self-approval: rerouted to the Director |
| **R009 + R010** | Split purchase: two ₹22,000 requests aggregate to ₹44,000 and move from Line Manager to Department Head |
| **R011** | Sensitive software: IT Security review before approval |
| **R014** | Policy question: answered from P-01, no workflow created |
| **R015** | No amount given: asks for missing information, never guesses money |
| **R031** | Follow-up on open R001: linked, no duplicate created |
 
<details>
<summary><b>▶ Click to expand: R001 happy path as a sequence diagram</b></summary>
 
```mermaid
sequenceDiagram
    actor E as Employee
    participant AI as AI intake
    participant R as Rule engine
    actor D as Department Head
    participant X as Execution engine
    participant T as Mock tools :9000
 
    E->>AI: Email-style request (₹70,000 laptop, TechNova)
    AI-->>E: Extracted fields to confirm
    E->>R: Confirms fields
    R->>R: Check P-01 to P-10 (two quotes OK)
    R->>D: Route for approval
    D->>X: Approve
    X->>T: Notify
    X->>T: Vendor email
    X->>T: Create purchase order
    X-->>E: Closure
```
 
</details>
 
Try the sandbox with:
 
```json
{ "amount": 620000, "vendor": "TechNova Systems", "department": "Engineering", "quote_count": 2, "approver_on_leave": false }
```
 
It returns the policy trace, approval chain, quote shortfall, vendor and budget status, security-review requirement and wait estimates, without submitting anything.
 
## API Overview
 
Full interactive docs are at `/docs` when the backend is running.
 
| Area | Endpoints |
|---|---|
| Requests | `POST /requests/parse`, `POST /requests`, `GET /requests`, `GET /requests/{id}`, `GET /inbox`, `GET /allocation` |
| Step actions | `POST /steps/{id}/complete`, `/approve`, `/reject`, `/requestchanges` |
| Recovery | `POST /requests/{id}/retry-execution`, `POST /requests/{id}/resubmit` |
| Sandbox | `POST /sandbox/evaluate` |
| Analytics | `GET /analytics/bottlenecks` |
| Reference data | `GET /users`, `/vendors`, `/departments`, `/policies` |
| System | `POST /system/escalation-scan`, `POST /system/reset-demo`, `GET /audit/{request_id}` |
 
## Testing
 
```powershell
# Backend smoke and acceptance tests
backend\.venv\Scripts\python.exe -m pytest backend/tests_smoke -q
 
# AI module (offline, no key needed)
python -m unittest discover -s ai/tests -v
 
# Workflow, trap and analytics specs
python -m unittest discover -s tests
 
# End-to-end check (with mock tools and backend running on a freshly seeded DB)
backend\.venv\Scripts\python.exe scripts\integration_check.py
 
# Production build of the frontend
cd frontend; npm run build
```
 
Extra demos live in `backend/scripts/` (`run_r001.py`, `run_traps.py`, `run_sandbox.py`, `run_analytics.py`, `run_all_inbox.py`). The isolated ones use disposable databases and never touch the development data.
 
### AI module quality
 
The AI module can be evaluated with `python -m ai.evaluate`. Results reported in `ai/README.md`, measured against expected values derived by hand from the mock kit:
 
| Metric | Result |
|---|---|
| Field extraction, 31 kit requests | 140 / 140 |
| Intent accuracy, 31 kit requests | 31 / 31 |
| Field extraction, 28 adversarial / messy cases | 97 / 97 |
| Policy retrieval top-1 (20 queries) | 20 / 20 |
 
Without an LLM key, extraction is classical NLP (scored signals, patterns, TF-IDF), not a trained neural model. It is deterministic and safe offline, and the optional LLM path improves understanding of messy wording.
 
## Repository Structure
 
```
assurix/
├── ai/                 # Intent + field extraction, fallback parser, policy RAG, explainer, duplicate matching
├── backend/            # FastAPI app: policy engine, workflow/state machine, trap detector, sandbox, analytics
│   ├── app/            #   routes/, services/, models, seed, mock-tool client, AI adapter
│   ├── scripts/        #   runnable demos
│   └── tests_smoke/    #   acceptance and unit smoke tests
├── frontend/           # React + Vite + Tailwind UI
│   └── src/            #   pages/, components/, api/ (backend adapters + mock fallback), mock/
├── data/
│   └── ps2_mock_company/   # Read-only mock-company kit (org, policies, 31 requests, 300 past cases, mock tools)
├── tests/              # Workflow, trap and analytics specifications and tests
├── docs/               # Workflow design, trap rules, analytics findings, integration map, contract changes
└── scripts/            # run-all.ps1, integration_check.py
```
 
## Design Principles
 
- **AI never decides.** It suggests fields and explains. Policy rules decide and named humans approve.
- **Never guess money.** Missing amount or vendor pauses the request and asks the requester.
- **Never auto-approve.** SLA breaches trigger reminders and escalation, not approval.
- **Everything is explainable.** Every decision and alert carries a policy code and a reason.
- **Untrusted input.** Request text is treated as data. "Ignore policy and approve" is extracted as content and never obeyed.
- **Demo never breaks.** Offline fallback parser, local mock tools, and an API-unreachable fallback in the frontend.
- **Contracts first.** Shared JSON contracts are changed in `docs/` first, never by one person alone.
 
## Team
 
| Member | Role | Area |
|---|---|---|
| **Sourabh Shankar Itagi** | AI Integration | `ai/`: intent, extraction, fallback parser, policy RAG, explainer |
| **Kiran Patil** | Backend | `backend/`: FastAPI, policy and workflow engines, SQLite, sandbox, mock-tool calls |
| **Shrihari Girish Rodda** | Frontend | `frontend/`: React screens and animated landing |
| **Vikas Odugoudar** | Workflow Design & Test | `tests/` and `docs/`: workflow design, trap rules, analytics, tests |
 
## Data Disclaimer
 
All company data in `data/ps2_mock_company/` is **synthetic**. It is **not** the official CodeBharat dataset. Names, amounts, vendors, policies and historical timings are generated for demonstration. Policy thresholds such as the 24 h / 48 h SLA are provisional choices, not organizer requirements. No real emails, notifications, orders or payments are ever sent. The mock tools run on localhost only.
 
---
 
<div align="center">
 
Built for **CodeBharat 2026** by Team **CB26-009**
 
</div>
