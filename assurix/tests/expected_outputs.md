# Expected outputs — all 31 inbox requests (Vikas)

Owner: Vikas (tests). Source: Architecture & Workflow Blueprint + policies
P-01…P-10 + mock-kit data in `data/`. These are the outputs the backend must
produce. Amounts are totals in INR.

**Order matters for trap detection (P-05):** a split alert fires only when an
earlier same-department + same-vendor request within 7 days has already been
processed. The "split warn" notes below assume requests are processed in
inbox order R001 → R031. Processing a request alone must not invent a split.

**Leave matters for routing (P-07):** Ms Fernandes is on leave 9–20 Nov
(delegate Shweta Pawar); Director Arjun Mehta is on leave 16–27 Nov with no
delegate, so his steps escalate/remain flagged — never auto-approved.

| ID | Request | Expected decision | Approver chain / key step | Policy / trap |
|---|---|---|---|---|
| R001 | Rohan, laptop ₹70,000, TechNova | Workflow created | Collect 2 quotes → budget check (Eng ₹3,80,000 left) → **Ms Fernandes** (Dept Head) → PO with `approved_by` → delivery | P-01, P-02, P-03, P-04, P-09, P-10 |
| R002 | Neha, mouse/keyboards ₹9,000, Sahyadri | Workflow created, fast path | Budget check → line manager (Ms Fernandes) → PO → delivery | P-01 (≤₹25k) |
| R003 | Imran, 50 chairs ₹1,80,000, Karnataka Furniture, 1 quote | Workflow created, blocked on quotes + budget | Collect 2 quotes → **budget exception (Finance Head)** — Ops only ₹60,000 left → Suresh Hegde → Finance Head → PO | P-02 block, P-04 block |
| R004 | Kiran, onboard Shree Ganesh, documents later | **Paused — clarification** | No workflow until GST + PAN + bank proof arrive | P-03 |
| R005 | Rohan, 20 SSDs ₹60,000, Apex IT Traders | **Rejected**, Procurement notified | No steps, no PO | P-03 blacklisted trap |
| R006 | Suresh, spare parts ₹90,000 urgent, QuickFix | Workflow created | Collect 2 quotes → budget exception (Ops ₹60,000) → **Arjun Mehta** (Suresh is Dept Head, cannot self-approve) → PO; 1-day SLA | P-02, P-04, P-06 urgent, P-08 |
| R007 | Ms Fernandes, 3 laptops ₹2,10,000, TechNova, 3 quotes | Workflow created | Budget check → **Arjun Mehta** (rerouted, P-08) → Finance Head → PO. Split warn vs R001 if R001 processed first (same dept+vendor, 6 days) | P-01, P-02 pass, P-05 warn, P-08 |
| R008 | Shweta, 4 monitors × ₹28,000 = ₹1,12,000, TechNova | Workflow created (unit price × qty) | Collect 2 quotes → budget check → Dept Head → Finance Head → PO. Split warn vs R007 if processed in order | P-01, P-02, P-05 warn |
| R009 | Neha, standing desk ₹22,000, Karnataka Furniture | Workflow created | Budget check → line manager → PO | P-01 (≤₹25k) |
| R010 | Neha, second desk ₹22,000, same vendor | Workflow created **as combined ₹44,000** | Budget check → **Department Head** (not line manager) → PO; alert links R009+R010 | **P-05 split trap** |
| R011 | Priya, DataSafe Analytics ₹1,50,000/yr, HR data | Workflow created | Collect 2 quotes → **IT security review (Vikram Rao — Priya cannot review own request)** → budget check → Vikram Rao (Dept Head) → Finance Head → PO | P-03 IT review, P-08 |
| R012 | Rahul, cleaning supplies ₹8,000, Greenleaf | Workflow created | Budget check → line manager (Suresh Hegde) → PO. SLA demo case: reminder day 2, escalation day 3 | P-01, P-06 |
| R013 | Imran, printer ₹18,000, no vendor | **Paused — clarification** (missing vendor) | No workflow, never guess a vendor | P-03/P-10 missing info |
| R014 | Rohan, policy question: keyboard limit | **Answered, no workflow** | Answer cites P-01: up to ₹25,000 needs line-manager approval; there is no "no approval" tier | Policy RAG |
| R015 | Kiran, 200 visitor passes, "small amount" | **Paused — missing information** (amount + vendor) | No workflow, never guess money | P-10 missing info |
| R016 | Mr Shetty (Finance), laptop ₹85,000, TechNova, quotes attached | Workflow created | Budget check → **Lakshmi Iyer** (Finance Dept Head; Shetty cannot self-approve chain) → PO | P-01, P-08 |
| R017 | Lakshmi Iyer (Finance Head), 2 laptops ₹5,50,000, 3 quotes | Workflow created | **Budget exception** (Finance budget ₹1,10,000) → Dept Head → Finance Head → Director chain, with self-approval reroutes — Lakshmi must not approve her own request at any step | P-01 (>₹5L), P-04, P-08 |
| R018 | Anita (Admin Head), lobby furniture ₹2,40,000, 3 quotes | Workflow created | Budget exception (Admin ₹1,60,000) → **Arjun Mehta** (rerouted) → Finance Head → PO | P-04, P-08 |
| R019 | Divya, onboard BrightPath Cables, all documents | Workflow created | Procurement Head approval → Finance Head approval → vendor becomes approved | P-03 pass, P-09 |
| R020 | Zoya, 10 headsets × ₹3,500 = ₹35,000, TechNova | Workflow created (unit × qty) | Budget check → Dept Head (Vikram Rao) → PO | P-01 |
| R021 | Rohan, urgent charger ₹3,000, "any vendor" | **Paused — clarification** (missing vendor) | Urgency does not skip vendor approval | P-03, P-06 |
| R022 | Imran, printer ink ₹6,500, Greenleaf | Workflow created | Budget check → line manager → PO. Request-changes demo case | P-01 |
| R023 | Neha, 20 CloudDesk licences ₹96,000 | Workflow created | Collect 2 quotes → budget check → Dept Head → PO | P-01, P-02 |
| R024 | Shweta, 6 training laptops ₹4,80,000, TechNova | Workflow created | Collect 3 quotes → budget exception (Eng ₹3,80,000) → Dept Head → Finance Head → PO | P-02 (3 quotes), P-04 |
| R025 | Rahul, safety gloves ₹12,000, QuickFix | Workflow created | Budget check → line manager → PO | P-01 |
| R026 | Ms Fernandes, whiteboards ₹24,000, Sahyadri | Workflow created | Budget check → **Arjun Mehta** (line manager is herself → reroute) → PO | P-01, P-08 |
| R027 | Suresh, forklift service ₹3,50,000, QuickFix, 2 quotes | Workflow created | Collect 3rd quote → budget exception (Ops ₹60,000) → Arjun Mehta (rerouted) → Finance Head → PO. Split warn vs R025 if in order | P-02, P-04, P-05 warn, P-08 |
| R028 | Manjunath, "use Apex again, changed ownership" | **Rejected** | Ownership change does not clear a blacklist; Procurement notified | P-03 blacklisted trap |
| R029 | Vikram (IT Head), server ₹6,20,000, TechNova, 3 quotes | Workflow created | Budget exception (IT ₹5,90,000) → **Arjun Mehta** (rerouted Dept Head step) → Finance Head → Director step → PO | P-01 (>₹5L), P-04, P-08 |
| R030 | Farhan (HR Head), festival hampers ₹1,10,000, 1 quote | Workflow created | Collect 2nd quote → budget check → **Arjun Mehta** (rerouted) → Finance Head → PO | P-02, P-08 |
| R031 | Rohan, "Any news on my laptop?" | **Follow-up linked to R001**, status shown | No duplicate workflow created | Duplicate/follow-up trap |

## Cross-cutting expectations (every request)

- Every decision shows its policy code (P-01…P-10) and reason — P-10.
- No PO without a named human approver (`approved_by`) — P-09. The mock PO
  tool itself refuses a PO with no approver.
- Approvals are strictly sequential — P-01. Escalation never auto-approves — P-06.
- Sandbox evaluation and request parsing write **nothing** to the database.
- Offline (no LLM key): fallback parser produces the same fields and R001
  still completes to PO.
