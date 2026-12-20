import React from "react";

const labels = ["Mail received", "AI understands", "Confirm fields", "Policy check", "Quotes & budget", "Human approval", "PO execution", "Delivery & closed"];
const icons = ["✉", "✦", "☑", "◇", "₹", "✓", "▤", "□"];
const groups = [/^mail$/, /^(parse|intent)$/, /^confirm$/, /^(policy|traps|block|vendor_onboarding|vendor_finance|security_review)$/, /^(quotes|quote_collection|budget|budget_check|budget_exception_approval)$/, /^(approve\d+|approval_\d+)$/, /^(execute|po_execution)$/, /^(delivery|delivery_confirmation|close)$/];
const colors = { completed: "#77e8bb", active: "#67d9ff", blocked: "#fca5a5", pending: "#64748b", skipped: "#64748b" };

export default function ProcessFlow({ detail }) {
  const request = detail.request || detail.ctx || {};
  const status = String(detail.status || "").toUpperCase();
  const steps = (detail.steps || []).filter(s => s.status !== "SUPERSEDED" && (!request.confirmed_json?.plan_start_id || s.id >= request.confirmed_json.plan_start_id));
  const purchase = !request.intent || request.intent === "purchase";
  const confirmed = Boolean(request.confirmed_json || detail.ctx);
  const parsed = Boolean(request.parsed_json || confirmed || status === "PARSED");
  const policy = Boolean(detail.policy || detail.policyTrace?.length);
  const states = labels.map((_, i) => {
    if (i === 0) return "completed";
    if (i === 1) return parsed ? "completed" : "active";
    if (i === 2) return confirmed ? "completed" : parsed ? "active" : "pending";
    if (!purchase && i > 3) return "skipped";
    const matching = steps.filter(s => groups[i].test(s.key || ""));
    const values = matching.map(s => String(s.status).toUpperCase());
    if (values.some(s => ["BLOCKED", "REJECTED"].includes(s))) return "blocked";
    if (i === 3 && status === "BLOCKED" && !steps.length) return "blocked";
    if (values.length && values.every(s => s === "COMPLETED")) return "completed";
    if (values.some(s => ["READY", "WAITING", "WAITING_APPROVAL", "IN_PROGRESS", "ESCALATED"].includes(s))) return "active";
    if (i === 3 && policy && !values.length) return "completed";
    if (i === 3 && confirmed && !policy) return "active";
    return "pending";
  });
  if (status === "CHANGES_REQUESTED") states[2] = "active";
  if (["BLOCKED", "REJECTED"].includes(status) && !states.includes("blocked")) {
    const index = states.indexOf("active");
    if (index >= 0) states[index] = "blocked";
  }
  return <section className="glass p-4 md:p-6 mb-6" aria-label="Process Flow">
    <div className="flex flex-wrap justify-between items-center gap-2">
      <h3 className="font-display text-xl font-semibold">Process Flow</h3>
      <span className="font-mono text-xs text-white/55">Live request status · {status}</span>
    </div>
    <div className="overflow-x-auto">
      <svg viewBox="0 0 1040 205" style={{width:"100%",minWidth:850}} role="img" aria-label={labels.map((label,i)=>label+": "+states[i]).join(", ")}>
        {labels.slice(0,-1).map((_,i)=>{
          const x=65+i*130, y=i%2?105:70, nextY=i%2?70:105;
          return <g key={i}><path d={`M ${x+37} ${y} L ${x+93} ${nextY}`} fill="none" stroke={colors[states[i]]} strokeWidth="2" strokeDasharray="3 6"/><path d={`M ${x+85} ${nextY-8} L ${x+93} ${nextY} L ${x+82} ${nextY+1}`} fill="none" stroke={colors[states[i]]}/></g>;
        })}
        {labels.map((label,i)=>{
          const x=65+i*130,y=i%2?105:70,c=colors[states[i]];
          return <g key={label} transform={`translate(${x} ${y})`}>
            <ellipse cy="5" rx="36" ry="15" fill={c} opacity=".13"/>
            <ellipse rx="36" ry="15" fill="#101b28" stroke={c} strokeWidth="1.5" style={{filter:states[i]==="pending"?"none":`drop-shadow(0 0 6px ${c})`}}/>
            <text y="-10" textAnchor="middle" fill={c} fontSize="28">{icons[i]}</text>
            <text y="5" textAnchor="middle" fill={c} fontSize="11">{String(i+1).padStart(2,"0")}</text>
            <rect x="-62" y="25" width="124" height="25" rx="12" fill="#101b28" stroke={c} strokeOpacity=".65"/>
            <text y="41" textAnchor="middle" fill="#e2e8f0" fontSize="11">{label}</text>
            <text y="65" textAnchor="middle" fill={c} fontSize="10">{states[i].toUpperCase()}</text>
          </g>;
        })}
      </svg>
    </div>
  </section>;
}
