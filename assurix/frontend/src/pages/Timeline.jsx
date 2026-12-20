import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Shell from "./Shell.jsx";
import ProcessFlow from "../components/ProcessFlow.jsx";
import TimelineStep from "../components/TimelineStep.jsx";
import PolicyTrace from "../components/PolicyTrace.jsx";
import TrapAlert from "../components/TrapAlert.jsx";
import ApprovalCard from "../components/ApprovalCard.jsx";
import { Loading, Empty, ErrorState } from "../components/States.jsx";
import { getRequest } from "../api/requests.js";
import { approveStep, completeStep, rejectStep, requestChanges } from "../api/approvals.js";
import EscalationDemo from "../components/EscalationDemo.jsx";
import { retryExecution } from "../api/system.js";
import { ROLES } from "../mock/data.js";

export default function Timeline() {
  const { id } = useParams();
  const [record, setRecord] = useState(undefined);
  const [error, setError] = useState(null);
  const [role, setRole] = useState("Ms Fernandes");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError(null);
    getRequest(decodeURIComponent(id)).then(setRecord).catch(setError);
  }, [id]);
  useEffect(load, [load]);

  const act = async (step, action, reason) => {
    setBusy(true); setError(null);
    try {
      const fn = action === "complete" ? completeStep : action === "reject" ? rejectStep : action === "requestchanges" ? requestChanges : approveStep;
      setRecord(await fn(record.id, step.key, role, reason));
    } catch (e) { setError(e); } finally { setBusy(false); }
  };

  return (
    <Shell kicker={`App · /requests/${id}`} title="Workflow Timeline">
      {error && <ErrorState error={error} onRetry={load} />}
      {record === undefined && !error && <Loading label="Loading workflow…" />}
      {record === null && (
        <>
          <Empty title="No workflow for this request yet" sub="Start it from the inbox — extract, confirm, and the 12-step workflow is created." />
          <Link to="/inbox" className="inline-block mt-6 px-6 py-3 rounded-full bg-white text-black font-semibold">Go to Inbox</Link>
        </>
      )}
      {record && (
        <>
          <ProcessFlow detail={record} />
          <div className="glass p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="font-display text-2xl font-semibold">{record.ctx.item} · ₹{Number(record.ctx.amount).toLocaleString("en-IN")}</p>
              <p className="text-white/55 mt-1">{record.ctx.requester} · {record.ctx.dept} · {record.ctx.vendor}</p>
            </div>
            <span className={`font-mono text-xs tracking-[0.2em] px-4 py-2.5 rounded-full border ${record.status === "COMPLETED" ? "border-mint/60 text-mint" : record.status === "BLOCKED" || record.status === "REJECTED" ? "border-red-300/60 text-red-300" : "border-amber-300/60 text-amber-200"}`}>● {record.status}</span>
            <label className="text-sm text-white/60">Acting role
              <select value={role} onChange={(e) => setRole(e.target.value)} className="ml-3 bg-black/40 border border-white/12 rounded-lg px-3 py-2 text-white">
                {ROLES.map((r) => <option key={r}>{r}</option>)}
              </select>
            </label>
          </div>
          {(record.status === "BLOCKED" || record.toolCalls?.some((t) => t.result.includes("failed"))) && (
            <button disabled={busy} onClick={async () => { setBusy(true); try { setRecord(await retryExecution(record.id)); } catch (e) { setError(e); } finally { setBusy(false); } }}
              className="mt-5 px-5 py-2.5 rounded-full border border-cyan2/60 text-cyan2 font-semibold text-sm disabled:opacity-40">
              Retry execution (mock tools)
            </button>
          )}
          {record.traps?.length > 0 && <div className="space-y-4 mt-6">{record.traps.map((t) => <TrapAlert key={t.type} trap={t} />)}</div>}
          {record.notes?.map((n) => <p key={n} className="font-mono text-xs text-amber-200 mt-4">{n}</p>)}
          <div className="grid lg:grid-cols-[1.35fr_1fr] gap-8 mt-10 items-start">
            <div className="relative">
              <div className="absolute left-[17px] top-2 bottom-2 w-[2px] bg-white/[0.08]" />
              {record.steps.map((s, i) => (
                <TimelineStep key={s.key} step={s} index={i}>
                  {(s.status === "waiting" || s.status === "ready") && s.action && (
                    <ApprovalCard step={s} actingRole={role} busy={busy} onAct={(a, r) => act(s, a, r)} />
                  )}
                </TimelineStep>
              ))}
            </div>
            <div className="space-y-6 lg:sticky lg:top-32">
              <PolicyTrace rows={record.policyTrace} />
              <div className="glass p-5">
                <h4 className="font-mono text-[11px] tracking-[0.28em] uppercase text-white/50 mb-4">Execution history · audit (P-10)</h4>
                {record.audit.length === 0 && <p className="text-white/50 text-sm">No decisions recorded yet.</p>}
                <div className="space-y-3">
                  {record.audit.map((a, i) => (
                    <p key={i} className="text-sm text-white/65"><span className="font-mono text-cyan2 text-xs">{a.policy}</span> · <b className="text-white">{a.actor}</b> — {a.action}{a.reason ? ` (“${a.reason}”)` : ""}</p>
                  ))}
                </div>
                {record.toolCalls?.length > 0 && (
                  <div className="mt-5 pt-4 border-t border-white/[0.07] font-mono text-xs space-y-2 text-mint">
                    {record.toolCalls.map((t) => <p key={t.tool}>{t.tool} → {t.result}</p>)}
                  </div>
                )}
              </div>
            </div>
          </div>
          {record.status === "WAITING_APPROVAL" && <EscalationDemo onDone={load} />}
        </>
      )}
    </Shell>
  );
}
