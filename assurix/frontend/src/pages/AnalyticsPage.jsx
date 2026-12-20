import { useEffect, useState } from "react";
import Shell from "./Shell.jsx";
import { AnalyticsChart } from "../components/sections/Proof.jsx";
import { Loading, ErrorState } from "../components/States.jsx";
import { getBottlenecks } from "../api/analytics.js";

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const load = () => { setError(null); getBottlenecks().then(setData).catch(setError); };
  useEffect(load, []);
  return (
    <Shell kicker="App · /analytics" title="Bottleneck Analytics">
      {error && <ErrorState error={error} onRetry={load} />}
      {!data && !error && <Loading label="Mining 300 past cases…" />}
      {data && (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5 mb-6">
            {data.stats.map((s) => (
              <div key={s.label} className="glass glass-hover p-6">
                <p className="font-display text-4xl font-bold">{s.value}<span className="text-cyan2 text-2xl">{s.suffix}</span></p>
                <p className="text-white/55 mt-2 text-sm">{s.label}</p>
              </div>
            ))}
          </div>
          <AnalyticsChart data={data} />
        </>
      )}
    </Shell>
  );
}
