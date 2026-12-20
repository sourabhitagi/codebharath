const DOT = { completed: "bg-mint text-black", waiting: "bg-amber-400 text-black", ready: "bg-cyan2 text-black", blocked: "bg-red-400 text-black", rejected: "bg-red-400 text-black", pending: "bg-white/15 text-white/60" };
const ICON = { completed: "✓", waiting: "!", ready: "→", blocked: "✕", rejected: "✕", pending: "·" };
export default function TimelineStep({ step, index, children }) {
  return (
    <div className="relative pl-14 pb-6">
      <div className={`absolute left-0 top-0 w-9 h-9 rounded-full grid place-items-center font-mono text-sm font-semibold ${DOT[step.status] || DOT.pending}`}>{ICON[step.status] || index + 1}</div>
      <div className="glass glass-hover p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h4 className="font-display font-semibold text-lg">{step.title}</h4>
          <span className="font-mono text-[11px] tracking-widest text-white/50 uppercase">{step.owner} · {step.status}</span>
        </div>
        <p className="text-white/60 mt-1.5 leading-relaxed">{step.desc}</p>
        <div className="flex flex-wrap gap-2 mt-3">
          {(step.policies || []).map((p) => <span key={p} className="font-mono text-[11px] px-2.5 py-1 rounded-full border border-indigo2/40 text-indigo-200">{p}</span>)}
        </div>
        {children}
      </div>
    </div>
  );
}
