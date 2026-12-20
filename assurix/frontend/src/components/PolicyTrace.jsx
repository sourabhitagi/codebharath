const BADGE = { pass: "text-mint border-mint/40", gate: "text-amber-300 border-amber-300/40", block: "text-red-300 border-red-300/40" };
export default function PolicyTrace({ rows = [] }) {
  return (
    <div className="glass p-5">
      <h4 className="font-mono text-[11px] tracking-[0.28em] uppercase text-white/50 mb-4">Policy trace · every decision cites its rule</h4>
      <div className="divide-y divide-white/[0.06]">
        {rows.map((r, i) => (
          <div key={i} className="py-3 flex gap-4 items-start">
            <span className="font-mono text-cyan2 text-sm w-12 shrink-0">{r.pid}</span>
            <div className="flex-1"><p className="font-medium">{r.name}</p><p className="text-white/55 text-sm mt-0.5">{r.why}</p></div>
            <span className={`font-mono text-[10px] tracking-widest px-2.5 py-1 rounded-full border ${BADGE[r.state]}`}>{r.state.toUpperCase()}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
