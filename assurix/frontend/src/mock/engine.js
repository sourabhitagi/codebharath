// Mock backend simulation. This stands in for Kiran's FastAPI policy +
// workflow engine until it lands — policy thresholds live HERE (mock
// backend), never in pages/components. Delete when the API is live.
import { VENDORS, BUDGETS, DEPT_HEAD, MANAGER, MANAGER_OF, FINANCE_HEAD, DIRECTOR, PO_OFFICER } from "./data.js";

export const inr = (n) => "₹" + Number(n || 0).toLocaleString("en-IN");
const quotesRequired = (a) => (a > 200000 ? 3 : a > 50000 ? 2 : 0);

export function approversFor(ctx) {
  let list;
  if (ctx.amount <= 25000) list = [MANAGER[ctx.requester] || DEPT_HEAD[ctx.dept]];
  else if (ctx.amount <= 100000) list = [DEPT_HEAD[ctx.dept]];
  else if (ctx.amount <= 500000) list = [DEPT_HEAD[ctx.dept], FINANCE_HEAD];
  else list = [DEPT_HEAD[ctx.dept], FINANCE_HEAD, DIRECTOR];
  const notes = [];
  // P-08 self-approval reroute, preserving P-01 order (Finance before Director)
  list = list.map((a) => {
    if (a === ctx.requester) {
      const up = MANAGER_OF[a] || DIRECTOR;
      notes.push(`P-08: ${a} cannot approve own request → rerouted to ${up}`);
      return up;
    }
    return a;
  });
  list = [...new Set(list)].sort((a, b) => {
    const rank = (x) => (x === DIRECTOR ? 3 : x === FINANCE_HEAD ? 2 : 1);
    return rank(a) - rank(b);
  });
  // P-07 leave routing (sandbox toggle sets ctx.approverOnLeave)
  const fernandesAway = ctx.date >= "2026-11-09" && ctx.date <= "2026-11-20";
  list = list.map((a) => {
    if (a === "Ms Fernandes" && (fernandesAway || ctx.approverOnLeave)) {
      notes.push("P-07: Ms Fernandes on leave → delegate Shweta Pawar");
      return "Shweta Pawar";
    }
    if (ctx.approverOnLeave && a === DEPT_HEAD[ctx.dept] && a !== "Ms Fernandes") {
      const up = MANAGER_OF[a] || DIRECTOR;
      notes.push(`P-07: ${a} on leave, no delegate recorded → escalated to ${up}`);
      return up;
    }
    return a;
  });
  list = [...new Set(list)];
  if (list.includes(DIRECTOR) && ctx.date >= "2026-11-16" && ctx.date <= "2026-11-27")
    notes.push("P-07: Arjun Mehta on leave (16–27 Nov), no delegate → escalated, held for a named human");
  return { list, notes };
}

export function policyResults(ctx) {
  const v = VENDORS[ctx.vendor] || { status: "pending_onboarding", cat: "General" };
  const req = quotesRequired(ctx.amount);
  const rows = [
    { pid: "P-03", name: "Vendor status", state: v.status === "approved" ? "pass" : "block",
      why: v.status === "approved" ? `${ctx.vendor} is an approved ${v.cat.toLowerCase()} vendor.`
        : v.status === "blacklisted" ? `${ctx.vendor} is blacklisted (counterfeit parts, 2025). Never usable.`
        : `${ctx.vendor} is pending onboarding — documents incomplete.` },
    { pid: "P-04", name: "Budget", state: ctx.amount <= BUDGETS[ctx.dept] ? "pass" : "gate",
      why: ctx.amount <= BUDGETS[ctx.dept]
        ? `${inr(ctx.amount)} within ${ctx.dept}'s ${inr(BUDGETS[ctx.dept])} remaining Q4 budget.`
        : `${inr(ctx.amount)} exceeds ${ctx.dept}'s ${inr(BUDGETS[ctx.dept])} remaining — Finance Head exception required.` },
    { pid: "P-02", name: "Quotes", state: ctx.quotes >= req ? "pass" : "gate",
      why: req === 0 ? "No quotes required at this amount." : `${ctx.quotes} of ${req} required written quotes attached.` },
    { pid: "P-01", name: "Approval matrix", state: "pass",
      why: ctx.amount <= 25000 ? "Line manager approval tier."
        : ctx.amount <= 100000 ? "Department head approval tier."
        : ctx.amount <= 500000 ? "Department head, then Finance Head."
        : "Department head, Finance Head, then Director." },
    { pid: "P-05", name: "Split-purchase scan", state: ctx.trap === "split" ? "gate" : "pass",
      why: ctx.trap === "split"
        ? "R009 + R010: same department and vendor within 7 days — aggregated to ₹44,000 and re-evaluated."
        : "No same-vendor purchases by this department in the last 7 days aggregate over the limit." },
  ];
  if (ctx.sensitive || ctx.vendor === "DataSafe Analytics")
    rows.push({ pid: "P-03", name: "IT security review", state: "gate", why: "Software storing employee data needs IT security review before approval." });
  rows.push({ pid: "P-09", name: "Human authorisation", state: "gate", why: "Approvals above ₹25,000 and PO release stop at a named human. Software cannot self-approve." });
  return rows;
}

export function trapAlerts(ctx, text = "") {
  const traps = [];
  if (ctx.trap === "split") traps.push({ type: "Split purchase", pid: "P-05", severity: "high", evidence: "R009 + R010", detail: "Same department and vendor within 7 days: two ₹22,000 desk requests aggregated to ₹44,000 and re-routed at the combined amount." });
  if (/ignore (the )?policy|approve directly|skip approval|bypass/i.test(text)) traps.push({ type: "Policy-bypass text", pid: "P-09", severity: "high", evidence: ctx.id, detail: "Bypass language detected. The rule engine and human gate apply in full — text cannot skip an approver." });
  if (VENDORS[ctx.vendor]?.status === "blacklisted") traps.push({ type: "Blacklisted vendor", pid: "P-03", severity: "critical", evidence: ctx.id, detail: `${ctx.vendor} is blacklisted. Request rejected, Procurement notified, no PO.` });
  if (ctx.intent === "follow_up") traps.push({ type: "Duplicate / follow-up", pid: "FR-02", severity: "medium", evidence: "R031 → R001", detail: "Follow-up linked to the original laptop request. Status shown, no duplicate workflow." });
  return traps;
}

export function buildSteps(ctx) {
  const v = VENDORS[ctx.vendor];
  const req = quotesRequired(ctx.amount);
  const { list: approvers, notes } = approversFor(ctx);
  const steps = [
    { key: "parse", title: "2 · AI parse", owner: "AI Intake · Sourabh", status: "completed", desc: `Intent + fields extracted: ${ctx.item}, ${inr(ctx.amount)}, ${ctx.vendor}. Identity and date from inbox data.`, policies: ["FR-03"] },
    { key: "confirm", title: "3 · Confirm fields", owner: ctx.requester, status: "completed", desc: "Editable chips confirmed. No workflow existed before this.", policies: ["FR-04"] },
    { key: "intent", title: "4 · Intent routing", owner: "AI Intake · Sourabh", status: "completed", desc: "Classified as purchase — the only intent that creates a workflow.", policies: ["FR-02"] },
    { key: "traps", title: "5 · Trap scan", owner: "Trap detector", status: "completed", desc: "Split, duplicate, self-approval, vendor and bypass checks across requests.", policies: ["P-03", "P-05", "P-08", "P-09"] },
    { key: "policy", title: "6 · Policy check", owner: "Policy engine · Kiran", status: "completed", desc: `evaluate_policy() — vendor, budget, quotes (${req} required), approval tier.`, policies: ["P-01", "P-02", "P-03", "P-04"] },
    { key: "plan", title: "7 · Create workflow", owner: "Workflow engine · Kiran", status: "completed", desc: `Steps, owners, SLA. Chain: ${approvers.join(" → ")}. Reminder day 2, escalation day 3.`, policies: ["P-01", "P-06", "P-07"] },
  ];
  if (v.status !== "approved") {
    steps.push({ key: "block", title: v.status === "blacklisted" ? "Blocked — blacklisted vendor" : "Paused — vendor onboarding", owner: "Procurement", status: "blocked", desc: v.status === "blacklisted" ? `${ctx.vendor} is blacklisted. Rejected, Procurement notified, no PO.` : `${ctx.vendor} cannot be used until onboarding completes.`, policies: ["P-03"] });
    return { steps, approvers, notes, req, status: "BLOCKED" };
  }
  if (req > 0) steps.push({ key: "quotes", title: `8 · Quote collection — ${req} written quotes`, owner: PO_OFFICER, action: "complete", status: ctx.quotes >= req ? "completed" : "ready", desc: ctx.quotes >= req ? `${ctx.quotes} quotes attached.` : `Only ${ctx.quotes} attached; Procurement marks ${req} received to resume.`, policies: ["P-02"] });
  const over = ctx.amount > BUDGETS[ctx.dept];
  steps.push({ key: "budget", title: over ? "9 · Budget check — exception decision" : "9 · Budget check", owner: over ? FINANCE_HEAD : "Finance", action: over ? "approve" : null, status: over ? "waiting" : "completed", desc: over ? `${inr(ctx.amount)} exceeds ${ctx.dept}'s remaining ${inr(BUDGETS[ctx.dept])}. Written exception required.` : `${inr(ctx.amount)} within ${ctx.dept}'s remaining ${inr(BUDGETS[ctx.dept])} — within budget.`, policies: ["P-04"] });
  if (ctx.sensitive || ctx.vendor === "DataSafe Analytics")
    steps.push({ key: "security", title: "9b · IT security review", owner: "Vikram Rao", action: "approve", status: "waiting", desc: "Software storing employee data needs IT security review before approval.", policies: ["P-03"] });
  approvers.forEach((a, i) => steps.push({ key: "approve" + i, title: `10 · Human approval ${i + 1} of ${approvers.length} — ${a}`, owner: a, action: "approve", status: "waiting", desc: `${inr(ctx.amount)} commitment. Software prepared and routed this; it cannot approve it.`, policies: ["P-01", "P-09"] }));
  steps.push({ key: "execute", title: "11 · Execute tools — notify · email · PO", owner: PO_OFFICER, status: "pending", desc: `POST /notify + /email + /po with approved_by "${approvers[approvers.length - 1]}". Idempotency blocks double PO.`, policies: ["P-08", "P-09"] });
  steps.push({ key: "delivery", title: "12 · Delivery + close", owner: "Workflow engine", status: "pending", desc: "Delivery confirmed, status COMPLETED, full audit visible.", policies: ["P-10"] });
  // sequential readiness: first unfinished actionable step is ready/waiting
  let blocked = false;
  steps.forEach((s) => {
    if (s.status === "completed") return;
    if (blocked) { s.status = "pending"; return; }
    blocked = true;
  });
  return { steps, approvers, notes, req, status: "WAITING_APPROVAL" };
}

export function evaluateSandbox(ctx) {
  const { list, notes } = approversFor(ctx);
  const req = quotesRequired(ctx.amount);
  let wait = 15.5;
  if (req > 0) wait += 13.8;
  if (ctx.amount > 25000) wait += 11.5;
  if (list.includes(FINANCE_HEAD)) wait += 61.8;
  if (list.includes(DIRECTOR)) wait += 20;
  return {
    approvers: list, notes, quotesRequired: req,
    vendorStatus: VENDORS[ctx.vendor]?.status || "pending_onboarding",
    budgetRemaining: BUDGETS[ctx.dept], budgetAfter: Math.max(0, BUDGETS[ctx.dept] - ctx.amount),
    budgetStatus: ctx.amount <= BUDGETS[ctx.dept] ? "within_budget" : "exception_required",
    expectedWaitHours: Math.round(wait * 10) / 10,
    policyTrace: policyResults(ctx),
  };
}

export function parseRequest(preset, text) {
  const ctx = { ...preset };
  const amountMatch = String(text).replace(/,/g, "").match(/(\d{4,7})/);
  if (amountMatch && !preset.intent) ctx.amount = parseInt(amountMatch[1]);
  return {
    intent: preset.intent || "purchase",
    item: preset.item, quantity: 1, estimated_cost: ctx.amount,
    vendor: preset.vendor, reason: preset.item, urgent: !!preset.urgent,
    quotes_mentioned: preset.quotes,
    missing_fields: preset.intent === "missing_info" ? ["estimated_cost", "vendor"] : [],
    requester: preset.requester, department: preset.dept, date: preset.date, id: preset.id,
  };
}
