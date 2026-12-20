export function Loading({ label = "Loading…" }) {
  return <div className="glass p-10 text-center text-white/60" role="status"><span className="inline-block w-5 h-5 border-2 border-white/20 border-t-cyan2 rounded-full animate-spin align-[-4px] mr-3" />{label}</div>;
}
export function Empty({ title, sub }) {
  return <div className="glass p-10 text-center"><p className="font-display text-xl">{title}</p>{sub && <p className="text-white/55 mt-2">{sub}</p>}</div>;
}
export function ErrorState({ error, onRetry }) {
  return (
    <div className="glass p-10 text-center border-red-400/30" role="alert">
      <p className="font-display text-xl text-red-300">Something needs attention</p>
      <p className="text-white/60 mt-2">{error?.message || "Request failed."}</p>
      {error?.missing_fields?.length > 0 && <p className="font-mono text-xs text-amber-300 mt-3">Missing: {error.missing_fields.join(", ")}</p>}
      {onRetry && <button onClick={onRetry} className="mt-5 px-5 py-2.5 rounded-full bg-white text-black font-semibold text-sm">Try again</button>}
    </div>
  );
}
