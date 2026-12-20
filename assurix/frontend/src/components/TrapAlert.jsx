const SEV = { critical: "text-red-300 border-red-300/50", high: "text-amber-300 border-amber-300/50", medium: "text-yellow-200 border-yellow-200/40" };
export default function TrapAlert({ trap }) {
  return (
    <div className="glass p-5 border-l-4 !border-l-red-400/70">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-red-300">⚠</span>
        <h4 className="font-display font-semibold">{trap.type}</h4>
        <span className="font-mono text-[11px] px-2.5 py-1 rounded-full border border-indigo2/40 text-indigo-200">{trap.pid}</span>
        <span className={`font-mono text-[10px] tracking-widest px-2.5 py-1 rounded-full border ${SEV[trap.severity] || SEV.high}`}>{(trap.severity || "high").toUpperCase()}</span>
        <span className="font-mono text-[11px] text-white/45">evidence {trap.evidence}</span>
      </div>
      <p className="text-white/60 mt-2 leading-relaxed">{trap.detail}</p>
    </div>
  );
}
