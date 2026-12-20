import { useState } from "react";
// Human gate card. Approve/Reject only for the named owner role.
export default function ApprovalCard({ step, actingRole, onAct, busy }) {
  const [reason, setReason] = useState("");
  const mine = step.owner === actingRole;
  const isComplete = step.action === "complete";
  return (
    <div className="mt-4 rounded-xl border border-amber-300/25 bg-amber-300/[0.04] p-4">
      <p className="font-mono text-[11px] tracking-widest text-amber-200 uppercase">
        {mine ? "Your authorisation is required" : `Waiting on ${step.owner} — switch role to decide`}
      </p>
      <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason (recorded in audit, P-10)"
        className="mt-3 w-full bg-black/30 border border-white/10 rounded-lg px-3.5 py-2.5 text-sm placeholder:text-white/30" />
      <div className="flex gap-3 mt-3">
        <button disabled={!mine || busy} onClick={() => onAct(isComplete ? "complete" : "approve", reason)}
          className="px-5 py-2.5 rounded-full bg-mint text-black font-semibold text-sm disabled:opacity-35 disabled:cursor-not-allowed">
          {busy ? "Submitting…" : isComplete ? "Mark complete" : `Approve as ${actingRole.split(" ")[0]}`}
        </button>
        {!isComplete && (
          <button disabled={!mine || busy} onClick={() => onAct("requestchanges", reason)}
            className="px-5 py-2.5 rounded-full border border-amber-300/50 text-amber-200 font-semibold text-sm disabled:opacity-35 disabled:cursor-not-allowed">
            Request changes
          </button>
        )}
        {!isComplete && (
          <button disabled={!mine || busy} onClick={() => onAct("reject", reason)}
            className="px-5 py-2.5 rounded-full border border-red-300/50 text-red-200 font-semibold text-sm disabled:opacity-35 disabled:cursor-not-allowed">
            Reject
          </button>
        )}
      </div>
    </div>
  );
}
