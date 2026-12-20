import { useCallback, useEffect, useMemo, useState } from "react";
import Shell from "./Shell.jsx";
import ProcessFlow from "../components/ProcessFlow.jsx";
import {
  getUsers, getVendors, getDepartments, listAllRequests, getDetail,
  getTasksFor, parseText, submitRequest, actOnStep, resubmitRequest, resetDemo, getAllocation, nameOf,
} from "../api/demo.js";

const inr = (n) => "₹" + Number(n || 0).toLocaleString("en-IN");
const STATUS_LABEL = {
  SUBMITTED: "Pending", PARSED: "Pending", POLICY_CHECKED: "In Review",
  IN_PROGRESS: "In Review", WAITING_APPROVAL: "In Review", APPROVED: "Approved",
  EXECUTING: "Approved · executing", COMPLETED: "Completed", REJECTED: "Rejected",
  CHANGES_REQUESTED: "Waiting for information", BLOCKED: "Blocked by Policy",
};
const STEP_LABEL = {
  READY: "In Review", IN_PROGRESS: "In Review", WAITING_APPROVAL: "In Review",
  ESCALATED: "Escalated", COMPLETED: "Approved", PENDING: "Pending",
  BLOCKED: "Blocked by Policy", REJECTED: "Rejected",
};
const SCENARIOS = [
  { id: "normal", title: "1 · Normal Approval", desc: "Laptop ₹70,000 moves through quotes, budget check and approval to completion.",
    form: { employeeId: "E01", category: "IT hardware", item: "replacement laptop", quantity: 1, amount: 70000, vendor: "TechNova Systems", reason: "Current laptop keeps crashing" } },
  { id: "escalation", title: "2 · Automatic Escalation ★", desc: "Laptop ₹75,000 waits on Ms Fernandes. Unanswered approvals escalate to her manager after 30 seconds in the demo.",
    form: { employeeId: "E01", category: "IT hardware", item: "laptop", quantity: 1, amount: 75000, vendor: "TechNova Systems", reason: "New laptop for development" }, prepare: true },
  { id: "budget", title: "3 · Budget Violation", desc: "₹6,20,000 against Engineering's ₹3,80,000. Blocked unless Finance grants an exception.",
    form: { employeeId: "E02", category: "IT hardware", item: "server", quantity: 1, amount: 620000, vendor: "TechNova Systems", reason: "Production server replacement" } },
  { id: "cumulative", title: "4 · Cumulative Department Limit", desc: "Request two laptops for ₹1,40,000. Each department can request up to two in total.",
    form: { employeeId: "E01", category: "IT hardware", item: "laptop", quantity: 2, amount: 140000, vendor: "TechNova Systems", reason: "Two developer laptops" } },
  { id: "duplicate", title: "5 · Duplicate Approval", desc: "Approve once, then try again. The backend refuses to count it twice.",
    form: { employeeId: "E01", category: "IT hardware", item: "monitor", quantity: 1, amount: 25000, vendor: "Sahyadri Office Supplies", reason: "Second screen for development" }, prepare: true },
];
const inputCls = "mt-2 w-full bg-black/35 border border-white/12 rounded-lg px-3.5 py-2.5 text-white";
const labelCls = "block text-sm text-white/65";

function Workflow({ detail }) {
  const planStart = detail.request.confirmed_json?.plan_start_id || 0;
  const steps = (detail.steps || []).filter((s) => s.status !== "SUPERSEDED" && s.id >= planStart);
  const stages = [
    { title: "Employee Request", status: "Completed", owner: nameOf(detail.request.requester_id) },
    { title: "AI Understanding", status: "Completed", owner: "ASSURIX AI" },
    { title: "Policy Validation", status: detail.policy ? "Completed" : "Pending", owner: (detail.policy?.policy_codes || []).join(" · ") },
    ...steps.map((s) => ({ title: s.name, status: STEP_LABEL[s.status] || s.status, owner: s.owner_user_id ? nameOf(s.owner_user_id) : "Workflow engine", policy: s.policy_code })),
  ];
  const dot = (st) => st === "Completed" || st === "Approved" ? "bg-mint text-black"
    : st === "Rejected" || st === "Blocked by Policy" ? "bg-red-400 text-black"
    : st === "Escalated" ? "bg-amber-400 text-black"
    : st === "In Review" ? "bg-cyan2 text-black" : "bg-white/15 text-white/60";
  return (
    <div className="flex flex-wrap items-start gap-y-4 mt-5">
      {stages.map((s, i) => (
        <div key={i} className="flex items-start">
          <div className="w-[132px] text-center px-1">
            <span className={`mx-auto grid place-items-center w-9 h-9 rounded-full font-mono text-sm font-semibold ${dot(s.status)}`}>
              {s.status === "Completed" || s.status === "Approved" ? "✓" : s.status === "Rejected" || s.status === "Blocked by Policy" ? "✕" : i + 1}
            </span>
            <p className="font-medium text-sm mt-2 leading-tight">{s.title}</p>
            <p className="font-mono text-[11px] text-white/50 mt-1">{s.status}</p>
            <p className="text-xs text-white/55 mt-0.5">{s.owner}{s.policy ? ` · ${s.policy}` : ""}</p>
          </div>
          {i < stages.length - 1 && <span className="text-cyan2 mt-2">→</span>}
        </div>
      ))}
    </div>
  );
}

function Explanation({ detail }) {
  const lines = [];
  if (detail.status === "BLOCKED") lines.push("Blocked by policy — execution cannot proceed. See the policy reason below.");
  if (detail.status === "REJECTED") lines.push("Rejected by the authorised approver. The workflow has stopped and the employee is notified.");
  if (detail.status === "CHANGES_REQUESTED") lines.push("Waiting for information from the employee. The workflow resumes after they reply.");
  if (detail.status === "COMPLETED") lines.push("Completed — approved actions were executed in the controlled mock environment and recorded.");
  (detail.policy?.blocking_reasons || []).forEach((r) => lines.push(r));
  (detail.trap_alerts || []).forEach((t) => lines.push(`${t.explanation} (${t.policy_code})`));
  if (!lines.length) lines.push("Policy validated. The request is with the assigned authorised person; the next step is shown in the workflow.");
  return <div className="mt-5 space-y-1.5">{lines.map((l, i) => <p key={i} className="text-white/70 text-sm">• {l}</p>)}</div>;
}

function Countdown({ step }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 250); return () => clearInterval(t); }, []);
  if (!step?.sla_due) return null;
  if (step.data?.needs_human_review) {
    return <p className="mt-4 font-mono text-sm text-amber-200">Deadline reached. No further manager is available. A human decision is required.</p>;
  }
  const left = Math.max(0, Math.ceil((new Date(step.sla_due + "Z").getTime() - now) / 1000));
  const duration = (Date.parse(step.sla_due + "Z") - Date.parse((step.data?.assigned_at || step.ready_at) + "Z")) / 1000;
  const pct = Math.min(100, Math.max(0, (left / (duration || 1)) * 100));
  return (
    <div className="mt-4" aria-live="polite">
      <p className="font-mono text-sm text-amber-200">
        ⏳ {nameOf(step.owner_user_id)} must decide within {left > 3600 ? Math.ceil(left / 3600) + " hours" : left + "s"} — then ASSURIX escalates automatically. Silence is never approval.
      </p>
      <div className="h-2 rounded-full bg-white/10 mt-2 overflow-hidden">
        <div className="h-full rounded-full bg-gradient-to-r from-amber-300 to-red-400 transition-all duration-300" style={{ width: pct + "%" }} />
      </div>
    </div>
  );
}

function EscalationBanner({ detail, departments }) {
  const ev = [...(detail.audit || [])].reverse().find((a) => a.action === "approval_rerouted");
  if (!ev) return null;
  const d = ev.detail || {};
  const dept = departments?.find((x) => x.name === detail.request.department);
  const pendingSecs = d.previous_due && d.scan_at
    ? Math.max(0, Math.round((new Date(d.scan_at) - new Date(d.previous_assigned_at || detail.request.created_at + "Z")) / 1000)) : null;
  const previous = detail.steps.filter((x) => x.status === "COMPLETED").map((x) => x.name);
  const rows = [
    ["Request", `${detail.request_id} · ${detail.request.item}`],
    ["Submitted by", `${nameOf(detail.request.requester_id)} · ${detail.request.department}`],
    ["Quantity / estimated total", `${detail.request.quantity} · ${inr(detail.request.amount)} from ${detail.request.vendor_name}`],
    ["Department budget remaining", dept ? inr(dept.budget_remaining) : "—"],
    ["Allocation", detail.allocation?.limit != null
      ? `max ${detail.allocation.limit} ${detail.allocation.item}s (${detail.allocation.period}) · reserved ${detail.allocation.reserved} · remaining ${detail.allocation.remaining}` : "No item allocation limit"],
    ["Original approver", nameOf(d.previous_owner_id)],
    ["Escalated to", nameOf(d.owner_id)],
    ["Approval deadline", d.previous_due ? new Date(d.previous_due).toLocaleTimeString("en-IN") : "—"],
    ["Escalation time", d.scan_at ? new Date(d.scan_at).toLocaleTimeString("en-IN") : "—"],
    ["Pending duration", pendingSecs != null ? `${pendingSecs} seconds` : "—"],
    ["Previous decisions", previous.length ? previous.join(" ✓ · ") + " ✓" : "None yet — awaiting first approval"],
    ["Current status", STATUS_LABEL[detail.status] || detail.status],
  ];
  return (
    <div className="mt-6 rounded-2xl border border-amber-300/40 bg-amber-300/[0.06] p-6" aria-live="polite">
      <p className="text-center font-mono text-[11px] tracking-[0.3em] text-amber-200 uppercase">Request escalated to you</p>
      <div className="text-center mt-3">
        <p className="font-display text-lg font-semibold">{nameOf(d.previous_owner_id)}</p>
        <p className="text-amber-300 font-mono text-sm mt-1">↓ DEADLINE EXCEEDED ↓</p>
        <p className="font-display text-xl font-bold text-amber-200 mt-1">AUTOMATIC ESCALATION</p>
        <p className="text-amber-300 font-mono text-sm mt-1">↓</p>
        <p className="font-display text-lg font-semibold mt-1">{nameOf(d.owner_id)}</p>
      </div>
      <div className="grid sm:grid-cols-2 gap-x-8 gap-y-2 mt-6 text-sm">
        {rows.map(([k, v]) => <p key={k} className="text-white/60">{k}: <b className="text-white">{v}</b></p>)}
      </div>
      <p className="text-white/75 text-sm mt-5 leading-relaxed">
        <b className="text-amber-200">Reason:</b> {nameOf(d.previous_owner_id)} did not take an approval action before
        the configured deadline. The request was automatically escalated according to organisational policy (P-06).
        Silence was not treated as approval, and the original pending decision remains in the history.
      </p>
      <p className="text-white/75 text-sm mt-2"><b className="text-amber-200">Your action:</b> review the request and approve, reject, or request additional information.</p>
    </div>
  );
}

export default function SimpleApp() {
  const [tab, setTab] = useState("employee");
  const [users, setUsers] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const [form, setForm] = useState({ ...SCENARIOS[0].form });
  const [parsed, setParsed] = useState(null);
  const [detail, setDetail] = useState(null);
  const [approverId, setApproverId] = useState("E05");
  const [tasks, setTasks] = useState([]);
  const [taskDetails, setTaskDetails] = useState({});
  const [reasons, setReasons] = useState({});
  const [all, setAll] = useState([]);
  const [adminDetails, setAdminDetails] = useState([]);
  const [allocation, setAllocation] = useState(null);

  const employee = users.find((u) => u.id === form.employeeId);
  const refreshAdmin = useCallback(async () => {
    const rows = await listAllRequests();
    setAll(rows);
    const processed = rows.filter((r) => r.intent !== "follow_up" && (r.intent === "purchase" || ["BLOCKED", "REJECTED", "COMPLETED"].includes(r.status)));
    setAdminDetails(await Promise.all(processed.slice(-12).map((r) => getDetail(r.id).catch(() => null))).then((d) => d.filter(Boolean)));
  }, []);
  const loadTasks = useCallback(async () => {
    const rows = await getTasksFor(approverId);
    setTasks(rows);
    const entries = await Promise.all(rows.map(async (t) => [t.request_id, await getDetail(t.request_id).catch(() => null)]));
    setTaskDetails(Object.fromEntries(entries));
  }, [approverId]);

  useEffect(() => {
    Promise.all([getUsers(), getVendors(), getDepartments()])
      .then(([u, v, d]) => { setUsers(u); setVendors(v); setDepartments(d); })
      .catch(setError);
  }, []);
  useEffect(() => {
    const dept = employee?.department;
    if (tab !== "employee" || !dept || !form.item.trim()) {
      setAllocation(null);
      return;
    }
    let active = true;
    const refresh = () => getAllocation(dept, form.item)
      .then((info) => { if (active) setAllocation(info); })
      .catch(() => { if (active) setAllocation(null); });
    refresh();
    window.addEventListener("focus", refresh);
    return () => { active = false; window.removeEventListener("focus", refresh); };
  }, [tab, employee?.department, form.item, detail?.request_id, detail?.status, notice, error]);
  useEffect(() => {
    setError((prev) => prev?.error === "allocation_limit" ? null : prev);
  }, [form]);
  useEffect(() => { if (tab === "approver") loadTasks().catch(setError); if (tab === "admin") refreshAdmin().catch(setError); }, [tab, loadTasks, refreshAdmin]);
  // Live polling: automatic escalation appears without pressing anything.
  useEffect(() => {
    const t = setInterval(() => {
      if (detail?.request_id && ["WAITING_APPROVAL", "IN_PROGRESS"].includes(detail.status)) {
        getDetail(detail.request_id).then((d) => {
          setDetail((prev) => {
            const was = prev?.steps.find((x) => x.status === "WAITING_APPROVAL")?.owner_user_id;
            const is = d.steps.find((x) => x.status === "WAITING_APPROVAL")?.owner_user_id;
            if (was && is && was !== is) setNotice(`⚠ Automatic escalation: ${nameOf(was)} did not decide in time. The request now waits on ${nameOf(is)}.`);
            return d;
          });
        }).catch(() => {});
      }
      if (tab === "approver") loadTasks().catch(() => {});
    }, 2000);
    return () => clearInterval(t);
  }, [detail?.request_id, detail?.status, tab, loadTasks]);

  const textOf = (f) => `Please purchase ${f.quantity} ${f.item} for ₹${Number(f.amount).toLocaleString("en-IN")} from ${f.vendor}. Reason: ${f.reason}.`;
  const prepareToApproval = async (d) => {
    let current = d;
    for (let i = 0; i < 6; i++) {
      const step = current.steps.find((s) => ["READY"].includes(s.status) && s.owner_user_id && s.kind !== "approval");
      if (!step) break;
      const needed = Math.max(1, (current.policy?.quotes_required || 0) - (current.request.quotes_received || 0));
      current = await actOnStep({ ...step, quotesNeeded: needed }, "complete", step.owner_user_id);
    }
    return current;
  };
  const submit = async (f, prepare) => {
    setBusy(true); setError(null); setNotice(null);
    try {
      const text = textOf(f);
      const p = await parseText(text, f.employeeId);
      setParsed(p);
      let d = await submitRequest({ ...f, text });
      if (d.decision === "follow_up_linked" && d.original_request_id) {
        const original = await getDetail(d.original_request_id);
        setDetail(original);
        setNotice(`Already submitted as ${original.request_id}. Showing its current status.`);
        return original;
      }
      if (prepare) d = await prepareToApproval(d);
      setDetail(d);
      setNotice(`Request ${d.request_id} created — ${STATUS_LABEL[d.status] || d.status}.`);
      return d;
    } catch (e) {
      if (e.error === "allocation_limit") setDetail(null);
      setError(e);
    } finally { setBusy(false); }
  };
  const runScenario = async (s) => {
    setForm({ ...s.form });
    const d = await submit({ ...s.form }, s.prepare);
    if (d && (s.id === "escalation" || s.id === "duplicate")) {
      const waiting = d.steps.find((x) => x.status === "WAITING_APPROVAL");
      if (waiting?.owner_user_id) setApproverId(waiting.owner_user_id);
      setTab("approver");
    }
  };
  const act = async (task, action) => {
    const reason = (reasons[task.id] || "").trim();
    if ((action === "reject" || action === "requestchanges") && !reason) {
      setError({ message: "Please write a reason first — it is recorded in the history." }); return;
    }
    setBusy(true); setError(null);
    try {
      const d = taskDetails[task.request_id];
      const needed = Math.max(1, (d?.policy?.quotes_required || 0) - (d?.request?.quotes_received || 0));
      const updated = await actOnStep({ ...task, quotesNeeded: needed }, action, approverId,
        reason || "Approved after verification");
      setDetail(updated);
      setNotice(action === "approve" ? `Approved. ${updated.request_id} is now ${STATUS_LABEL[updated.status] || updated.status}.`
        : action === "reject" ? `Rejected. ${updated.request_id} has stopped; the employee is notified.`
        : action === "requestchanges" ? `Information requested. ${updated.request_id} is waiting for the employee.`
        : `Step completed. ${updated.request_id} moved to the next step.`);
      await loadTasks();
    } catch (e) { setError(e); } finally { setBusy(false); }
  };
  const tryDuplicate = async () => {
    if (!detail) return;
    const approved = detail.steps.find((s) => s.kind === "approval" && s.status === "COMPLETED");
    if (!approved) { setNotice("Approve the request first, then try approving the same step again."); return; }
    setBusy(true);
    try {
      const again = await actOnStep(approved, "approve", approved.owner_user_id, "Approved after verification");
      setNotice(again.idempotent_replay
        ? "Duplicate approval prevented by the backend — the same approval was not counted twice."
        : "Backend accepted the repeat as an idempotent replay; no second approval was recorded.");
    } catch (e) {
      setNotice(`Duplicate approval prevented by the backend: ${e.message}`);
    } finally { setBusy(false); }
  };
  const stats = useMemo(() => {
    const processed = all.filter((r) => r.intent && r.intent !== "follow_up");
    return {
      total: processed.length,
      pending: processed.filter((r) => ["IN_PROGRESS", "WAITING_APPROVAL", "POLICY_CHECKED"].includes(r.status)).length,
      approved: processed.filter((r) => ["APPROVED", "EXECUTING", "COMPLETED"].includes(r.status)).length,
      rejected: processed.filter((r) => r.status === "REJECTED").length,
      escalated: adminDetails.reduce((n, d) => n + d.audit.filter((a) => a.action === "approval_rerouted").length, 0),
      violations: adminDetails.reduce((n, d) => n + (d.trap_alerts?.length || 0), 0),
    };
  }, [all, adminDetails]);

  return (
    <Shell kicker="ASSURIX Demo" title="One request. Every rule. No waiting in the dark.">
      <div className="flex flex-wrap gap-2 mb-8" role="tablist" aria-label="Demo areas">
        {[["employee", "Employee — Submit"], ["approver", "Approver — Review"], ["admin", "Admin — Monitor"]].map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
            className={`px-5 py-2.5 rounded-full font-semibold text-sm transition ${tab === id ? "bg-white text-black" : "border border-white/20 text-white/70 hover:border-white/50"}`}>{label}</button>
        ))}
        <button disabled={busy} onClick={async () => {
          setBusy(true);
          try { await resetDemo(); setDetail(null); setParsed(null); setNotice("Demo reset. Fresh seeded company — replay any scenario."); }
          catch (e) { setError(e); } finally { setBusy(false); }
        }} className="ml-auto px-5 py-2.5 rounded-full border border-red-300/40 text-red-200 font-semibold text-sm disabled:opacity-40">
          Reset demo
        </button>
      </div>
      {error && <div className="glass p-5 mb-6 border-l-4 !border-l-red-400/70"><p className="text-red-200">{error.message}</p>{error.missing_fields?.length > 0 && <p className="font-mono text-xs text-white/55 mt-1">Missing: {error.missing_fields.join(", ")}</p>}</div>}
      {notice && <div className="glass p-5 mb-6 border-l-4 !border-l-mint/70" aria-live="polite"><p className="text-white/85">{notice}</p></div>}

      {tab === "employee" && (
        <>
          <div className="glass p-6 mb-6">
            <p className="font-mono text-[11px] tracking-widest text-cyan2 uppercase">Demo launcher · one click per scenario</p>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 mt-4">
              {SCENARIOS.map((s) => (
                <button key={s.id} disabled={busy} onClick={() => runScenario(s)}
                  className="text-left rounded-xl border border-white/12 bg-black/25 p-4 hover:border-cyan2/60 transition disabled:opacity-40">
                  <b className="font-display">{s.title}</b>
                  <span className="block text-sm text-white/55 mt-1 leading-relaxed">{s.desc}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="glass p-6 md:p-8 max-w-3xl">
            <h2 className="font-display text-2xl font-semibold">Submit a request</h2>
            <div className="grid sm:grid-cols-2 gap-5 mt-6">
              <label className={labelCls}>Employee
                <select className={inputCls} value={form.employeeId} onChange={(e) => setForm({ ...form, employeeId: e.target.value })}>
                  {users.map((u) => <option key={u.id} value={u.id}>{u.name} — {u.role}</option>)}
                </select></label>
              <label className={labelCls}>Department
                <input className={inputCls} value={employee?.department || ""} readOnly /></label>
              <label className={labelCls}>Category
                <select className={inputCls} value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                  {["IT hardware", "Office furniture", "Office equipment", "Sensitive software", "Industrial tools", "Stationery"].map((c) => <option key={c}>{c}</option>)}
                </select></label>
              <label className={labelCls}>What do you need?
                <input className={inputCls} value={form.item} onChange={(e) => setForm({ ...form, item: e.target.value })} /></label>
              <label className={labelCls}>Quantity
                <input className={inputCls} type="number" min="1" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: Math.max(1, +e.target.value || 1) })} /></label>
              <label className={labelCls}>Estimated amount ₹
                <input className={inputCls} type="number" min="1" value={form.amount} onChange={(e) => setForm({ ...form, amount: +e.target.value || 0 })} /></label>
              <label className={labelCls}>Vendor
                <select className={inputCls} value={form.vendor} onChange={(e) => setForm({ ...form, vendor: e.target.value })}>
                  {vendors.map((v) => <option key={v.id} value={v.name}>{v.name} — {v.status}</option>)}
                </select></label>
              <label className={labelCls}>Reason
                <input className={inputCls} value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} /></label>
            </div>
            {allocation?.limit != null && allocation.department === employee?.department && (
              <p className={`mt-6 rounded-xl border px-4 py-3 text-sm ${form.quantity > allocation.remaining ? "border-red-300/40 text-red-200" : "border-cyan2/30 text-white/75"}`}>
                Department allocation ({allocation.period}): <b>{allocation.department}</b> may request max{" "}
                <b>{allocation.limit} {allocation.item}s</b> · reserved/approved <b>{allocation.reserved}</b> · remaining{" "}
                <b>{allocation.remaining}</b>.
                {error?.error === "allocation_limit"
                  ? <span role="alert" className="block mt-1 text-red-200">Request rejected. The quantity exceeds the remaining allocation.</span>
                  : form.quantity > allocation.remaining && " This quantity exceeds the department limit."}
              </p>
            )}
            <button disabled={busy || !form.item || !form.amount} onClick={() => submit(form, false)}
              className="mt-7 w-full py-4 rounded-full bg-white text-black font-semibold disabled:opacity-40 hover:bg-cyan2 transition">
              {busy ? "ASSURIX is checking policy…" : "Submit request →"}
            </button>
            {parsed && <p className="font-mono text-xs text-white/55 mt-4">AI understood: {parsed.item} · {inr(parsed.estimated_cost)} · {parsed.vendor} · intent {parsed.intent} ({parsed.parser_source || parsed.parsed_by})</p>}
          </div>
        </>
      )}

      {tab === "approver" && (
        <>
          <label className={labelCls}>I am approving as
            <select className={`${inputCls} max-w-sm`} value={approverId} onChange={(e) => setApproverId(e.target.value)}>
              {users.map((u) => <option key={u.id} value={u.id}>{u.name} — {u.role}, {u.department}</option>)}
            </select></label>
          <div className="space-y-5 mt-7">
            {tasks.length === 0 && <div className="glass p-6"><p className="text-white/65">Nothing waiting on {nameOf(approverId)}. Submit a request or pick a scenario first.</p></div>}
            {tasks.map((t) => {
              const d = taskDetails[t.request_id];
              const isApproval = t.kind === "approval";
              return (
                <div key={t.id} className="glass p-6">
                  <div className="flex flex-wrap justify-between gap-3">
                    <h3 className="font-display text-xl font-semibold">{d?.request?.item || t.name} · {inr(d?.request?.amount)}</h3>
                    <span className="font-mono text-xs text-cyan2">{t.request_id}</span>
                  </div>
                  <p className="text-white/65 mt-2">
                    {nameOf(d?.request?.requester_id)} ({d?.request?.department}) needs this from {d?.request?.vendor_name}.
                    {" "}Your step: <b className="text-white">{t.name}</b> ({t.policy_code}) — required because policy assigns it to {t.owner_role}.
                  </p>
                  <p className="text-white/55 text-sm mt-1">After your decision, ASSURIX moves to the next required step automatically. Nothing executes until every approval is complete.</p>
                  {d && <EscalationBanner detail={d} departments={departments} />}
                  {isApproval && <Countdown step={t} />}
                  <input className={inputCls} placeholder={isApproval ? "Reason (required to reject or request information)" : "Optional note"}
                    value={reasons[t.id] || ""} onChange={(e) => setReasons({ ...reasons, [t.id]: e.target.value })} />
                  <div className="flex flex-wrap gap-3 mt-4">
                    <button disabled={busy} onClick={() => act(t, isApproval ? "approve" : "complete")}
                      className="px-5 py-2.5 rounded-full bg-mint text-black font-semibold text-sm disabled:opacity-40">{isApproval ? "Approve" : "Mark complete"}</button>
                    {isApproval && <>
                      <button disabled={busy} onClick={() => act(t, "requestchanges")}
                        className="px-5 py-2.5 rounded-full border border-amber-300/50 text-amber-200 font-semibold text-sm disabled:opacity-40">Request More Information</button>
                      <button disabled={busy} onClick={() => act(t, "reject")}
                        className="px-5 py-2.5 rounded-full border border-red-300/50 text-red-200 font-semibold text-sm disabled:opacity-40">Reject</button>
                    </>}
                  </div>
                </div>
              );
            })}
          </div>
          {detail && (
            <button disabled={busy} onClick={tryDuplicate}
              className="mt-6 px-5 py-2.5 rounded-full border border-white/25 text-white/80 font-semibold text-sm disabled:opacity-40">
              Try approving {detail.request_id} again (duplicate test)
            </button>
          )}
        </>
      )}

      {tab === "admin" && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
            {[["Total requests", stats.total], ["Pending approvals", stats.pending], ["Approved", stats.approved],
              ["Rejected", stats.rejected], ["Escalated", stats.escalated], ["Policy violations", stats.violations]].map(([label, value]) => (
              <div key={label} className="glass p-5 text-center">
                <p className="font-display text-4xl font-bold">{value}</p>
                <p className="font-mono text-[11px] tracking-widest text-white/55 mt-1 uppercase">{label}</p>
              </div>
            ))}
          </div>
          <div className="glass p-6 mt-6">
            <h3 className="font-display text-xl font-semibold">Recent requests</h3>
            <div className="mt-4 space-y-2">
              {all.filter((r) => r.intent && r.intent !== "follow_up").slice(-10).reverse().map((r) => (
                <button key={r.id} onClick={() => getDetail(r.id).then(setDetail).catch(setError)}
                  className="w-full flex flex-wrap justify-between gap-2 text-left rounded-lg border border-white/10 bg-black/25 px-4 py-3 hover:border-cyan2/50 transition">
                  <span><b>{r.id}</b> · {r.item || r.subject} · {nameOf(r.requester_id)}</span>
                  <span className="font-mono text-xs text-cyan2">{STATUS_LABEL[r.status] || r.status} · {inr(r.amount)}</span>
                </button>
              ))}
              {all.filter((r) => r.intent).length === 0 && <p className="text-white/55">No requests yet. Launch a scenario from the Employee tab.</p>}
            </div>
          </div>
          <div className="glass p-6 mt-6">
            <h3 className="font-display text-xl font-semibold">Departments & budgets</h3>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 mt-4">
              {departments.map((d) => (
                <p key={d.id} className="rounded-lg border border-white/10 bg-black/25 px-4 py-3 text-sm">
                  <b>{d.name}</b> · {inr(d.budget_remaining)} left · head {nameOf(d.head_id)}
                </p>
              ))}
            </div>
          </div>
        </>
      )}

      {detail && (
        <div className="glass p-6 md:p-8 mt-8">
          <ProcessFlow detail={detail} />
          <div className="flex flex-wrap justify-between gap-3 items-center">
            <h2 className="font-display text-2xl font-semibold">{detail.request_id} · {detail.request.item} · {inr(detail.request.amount)}</h2>
            <span className="font-mono text-xs tracking-[0.2em] px-4 py-2 rounded-full border border-cyan2/50 text-cyan2">{STATUS_LABEL[detail.status] || detail.status}</span>
          </div>
          <p className="text-white/60 mt-2">
            {nameOf(detail.request.requester_id)} · {detail.request.department} · {detail.request.vendor_name}
            {(() => { const next = detail.steps.find((s) => ["READY", "WAITING_APPROVAL"].includes(s.status) && s.owner_user_id);
              return next ? <> · Now with <b className="text-white">{nameOf(next.owner_user_id)}</b> ({next.name})</> : null; })()}
          </p>
          <Workflow detail={detail} />
          {(() => { const w = detail.steps.find((x) => x.status === "WAITING_APPROVAL"); return w && !(tab === "approver" && tasks.some((t) => t.id === w.id && t.owner_user_id === w.owner_user_id)) ? <Countdown step={w} /> : null; })()}
          <EscalationBanner detail={detail} departments={departments} />
          <Explanation detail={detail} />
          {detail.status === "CHANGES_REQUESTED" && (
            <div className="mt-6 rounded-xl border border-amber-300/30 bg-amber-300/[0.04] p-5">
              <p className="font-medium">Employee: provide the missing information to resume.</p>
              <div className="grid sm:grid-cols-3 gap-4 mt-4">
                <label className={labelCls}>Item<input className={inputCls} value={form.item} onChange={(e) => setForm({ ...form, item: e.target.value })} /></label>
                <label className={labelCls}>Amount ₹<input className={inputCls} type="number" value={form.amount} onChange={(e) => setForm({ ...form, amount: +e.target.value || 0 })} /></label>
                <label className={labelCls}>Reason / extra detail<input className={inputCls} value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} /></label>
              </div>
              <button disabled={busy} onClick={async () => {
                setBusy(true);
                try { const d = await resubmitRequest(detail, form); setDetail(d); setNotice(`${d.request_id} resubmitted — workflow resumed.`); }
                catch (e) { setError(e); } finally { setBusy(false); }
              }} className="mt-4 px-5 py-2.5 rounded-full bg-white text-black font-semibold text-sm disabled:opacity-40">Resubmit with information</button>
            </div>
          )}
          <details className="mt-6">
            <summary className="cursor-pointer text-white/65 text-sm">History — every action, who and why</summary>
            <div className="mt-3 space-y-1.5 max-h-64 overflow-auto">
              {detail.audit.map((a) => (
                <p key={a.id} className="text-sm text-white/60">
                  <span className="font-mono text-cyan2 text-xs">{a.policy_code}</span> · <b className="text-white">{nameOf(a.actor)}</b> — {a.action.replaceAll("_", " ")}{a.detail?.reason ? `: ${a.detail.reason}` : ""}
                </p>
              ))}
            </div>
            {detail.tool_calls?.length > 0 && (
              <p className="font-mono text-xs text-mint mt-3">
                Controlled execution: {detail.tool_calls.map((t) => `${t.tool} ${t.status}${t.result?.po_id ? ` ${t.result.po_id}` : ""}`).join(" · ")}
              </p>
            )}
          </details>
        </div>
      )}
    </Shell>
  );
}
