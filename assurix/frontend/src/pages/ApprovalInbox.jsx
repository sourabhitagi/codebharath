import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Shell from "./Shell.jsx";
import ApprovalCard from "../components/ApprovalCard.jsx";
import { Loading, Empty, ErrorState } from "../components/States.jsx";
import { getInbox, approveStep, completeStep, rejectStep, requestChanges } from "../api/approvals.js";
import EscalationDemo from "../components/EscalationDemo.jsx";
import { ROLES } from "../mock/data.js";

export default function ApprovalInbox() {
  const [role, setRole] = useState("Ms Fernandes");
  const [tasks, setTasks] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setTasks(null); setError(null);
    getInbox(role).then(setTasks).catch(setError);
  }, [role]);
  useEffect(load, [load]);

  const act = async (task, action, reason) => {
    setBusy(true); setError(null);
    try {
      const fn = action === "complete" ? completeStep : action === "reject" ? rejectStep : action === "requestchanges" ? requestChanges : approveStep;
      await fn(task.requestId, task.step.key, role, reason);
      load();
    } catch (e) { setError(e); } finally { setBusy(false); }
  };

  return (
    <Shell kicker="App · /approvals" title="Approval Inbox">
      <label className="text-sm text-white/60">Role switcher (simulated login)
        <select value={role} onChange={(e) => setRole(e.target.value)} className="ml-3 bg-black/40 border border-white/12 rounded-lg px-3.5 py-2.5 text-white">
          {ROLES.map((r) => <option key={r}>{r}</option>)}
        </select>
      </label>
      <div className="mt-8 space-y-5">
        {error && <ErrorState error={error} onRetry={load} />}
        {!tasks && !error && <Loading label={`Loading tasks for ${role}…`} />}
        {tasks && tasks.length === 0 && <Empty title={`Nothing waiting on ${role}`} sub="Start a workflow from the inbox, or switch role to the named approver." />}
        {tasks?.map((t) => (
          <div key={t.requestId + t.step.key} className="glass p-6">
            <div className="flex flex-wrap justify-between gap-3">
              <h3 className="font-display text-xl font-semibold">{t.step.title}</h3>
              <Link to={`/requests/${encodeURIComponent(t.requestId)}`} className="font-mono text-xs text-cyan2">{t.requestId} · open timeline →</Link>
            </div>
            <p className="text-white/60 mt-2">{t.ctx.requester} · {t.ctx.item} · ₹{Number(t.ctx.amount).toLocaleString("en-IN")} · {t.ctx.vendor}</p>
            <p className="text-white/55 mt-1">{t.step.desc}</p>
            <ApprovalCard step={t.step} actingRole={role} busy={busy} onAct={(a, r) => act(t, a, r)} />
          </div>
        ))}
      </div>
      <EscalationDemo onDone={load} />
    </Shell>
  );
}
