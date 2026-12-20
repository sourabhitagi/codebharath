import { useState } from "react";
import { runEscalationScan } from "../api/system.js";

// Website-only P-06 demo: simulate time passing so judges can see the
// reminder and the reroute to the next authority without any terminal.
export default function EscalationDemo({ onDone }) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const run = async (days) => {
    setBusy(true); setError(null);
    try {
      const r = await runEscalationScan(days);
      setResult({ days, ...r });
      onDone?.();
    } catch (e) { setError(e); } finally { setBusy(false); }
  };
  return (
    <div className="glass p-6 mt-8 border-l-4 !border-l-amber-300/70">
      <p className="font-mono text-[11px] tracking-widest text-amber-200 uppercase">Demo · P-06 SLA escalation</p>
      <h3 className="font-display text-xl font-semibold mt-2">Approver doesn't act? It goes to the next authority.</h3>
      <p className="text-white/60 mt-2 leading-relaxed">
        Reminder after 1 working day. After the 2-day SLA, the approval reroutes to the
        delegate or manager — never auto-approved. Simulate the clock here:
      </p>
      <div className="flex flex-wrap gap-3 mt-5">
        <button disabled={busy} onClick={() => run(1)}
          className="px-5 py-2.5 rounded-full border border-amber-300/50 text-amber-200 font-semibold text-sm disabled:opacity-40 hover:bg-amber-300/10 transition">
          {busy ? "Scanning…" : "Simulate +1 day · send reminder"}
        </button>
        <button disabled={busy} onClick={() => run(3)}
          className="px-5 py-2.5 rounded-full bg-amber-300 text-black font-semibold text-sm disabled:opacity-40 hover:bg-amber-200 transition">
          {busy ? "Scanning…" : "Simulate +3 days · escalate to next authority"}
        </button>
      </div>
      {error && <p className="text-red-300 text-sm mt-4">{error.message}</p>}
      {result && (
        <div className="mt-5 space-y-2 text-sm" aria-live="polite">
          <p className="font-mono text-xs text-white/55">
            Scan at +{result.days} day(s) · {result.scanned} waiting approval(s) checked ·
            {" "}{result.reminders_sent} reminder(s) · {result.escalations} escalation(s)
          </p>
          {result.rerouted?.map((r) => (
            <p key={r.step_id} className="text-amber-200">
              ⚠ {r.request_id}: {r.fromName} didn't decide in time → rerouted to <b>{r.toName}</b> ({r.reason.replaceAll("_", " ")}, P-06). Switch role to {r.toName} to approve.
            </p>
          ))}
          {result.rerouted?.length === 0 && result.reminders_sent > 0 && (
            <p className="text-white/65">Reminder sent to the waiting approver. Simulate +3 days to see the reroute.</p>
          )}
          {result.rerouted?.length === 0 && result.reminders_sent === 0 && (
            <p className="text-white/65">Nothing was overdue. Start a workflow and leave it waiting on an approver first.</p>
          )}
          {result.needs_human_review?.length > 0 && (
            <p className="text-red-300">No eligible delegate or manager — held for human resolution, not auto-approved.</p>
          )}
        </div>
      )}
    </div>
  );
}
