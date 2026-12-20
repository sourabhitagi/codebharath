import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Shell from "./Shell.jsx";
import { Loading, Empty, ErrorState } from "../components/States.jsx";
import { listRequests, parseRequest } from "../api/requests.js";
import { PRESETS } from "../mock/data.js";

export default function Inbox() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(PRESETS[0]);
  const [text, setText] = useState(PRESETS[0].text);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const load = () => { setError(null); listRequests().then(setItems).catch(setError); };
  useEffect(load, []);

  const analyse = async () => {
    setBusy(true); setError(null);
    try {
      const parsed = await parseRequest(selected, text);
      sessionStorage.setItem("assurix-meridian-parse", JSON.stringify({ preset: selected, text, parsed }));
      navigate("/confirm");
    } catch (e) { setError(e); } finally { setBusy(false); }
  };

  return (
    <Shell kicker="App · /inbox" title="Inbox / New Request">
      {error && <ErrorState error={error} onRetry={load} />}
      {!items && !error && <Loading label="Loading inbox…" />}
      {items && items.length === 0 && <Empty title="Inbox zero" sub="No requests waiting. Intent, handled." />}
      {items && items.length > 0 && (
        <div className="glass p-6 mb-6">
          <p className="font-mono text-[11px] tracking-widest text-cyan2 uppercase">Demo guide · everything runs on this website</p>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-x-8 gap-y-2 mt-4 text-sm text-white/65">
            <p><b className="text-white">R001</b> full journey → PO → COMPLETED</p>
            <p><b className="text-white">R007</b> self-approval reroute (P-08)</p>
            <p><b className="text-white">R005</b> blacklisted vendor blocked (P-03)</p>
            <p><b className="text-white">R011</b> IT security review first (P-03)</p>
            <p><b className="text-white">R004</b> pending vendor onboarding</p>
            <p><b className="text-white">R029</b> Director approval chain (P-01)</p>
            <p><b className="text-white">R009+R010</b> split-purchase trap (P-05)</p>
            <p><b className="text-white">R014</b> policy question, no workflow</p>
            <p><b className="text-white">R015</b> missing amount — asks, never guesses</p>
            <p><b className="text-white">R031</b> follow-up linked to R001</p>
            <p><b className="text-white">Approvals page</b> +3 days escalation (P-06)</p>
            <p><b className="text-white">Sandbox / Analytics</b> what-if + bottleneck</p>
          </div>
        </div>
      )}
      {items && items.length > 0 && (
        <div className="grid lg:grid-cols-[1fr_1.15fr] gap-6 items-start">
          <div className="space-y-3">
            {PRESETS.map((p) => (
              <button key={p.id} onClick={() => { setSelected(p); setText(p.text); }} aria-pressed={selected.id === p.id}
                className={`glass glass-hover w-full text-left p-5 ${selected.id === p.id ? "!border-cyan2/60" : ""}`}>
                <span className="flex justify-between gap-3"><b className="font-display">{p.title}</b><span className="font-mono text-xs text-cyan2">{p.id}</span></span>
                <span className="block text-white/55 text-sm mt-1">{p.sub}</span>
              </button>
            ))}
          </div>
          <div className="glass p-6 md:p-7 lg:sticky lg:top-32">
            <p className="font-mono text-[11px] tracking-widest text-white/45">FROM {selected.requester.toUpperCase()} · {selected.dept.toUpperCase()} · {selected.date}</p>
            <label className="block mt-5 text-sm text-white/60" htmlFor="req-text">Email-style request</label>
            <textarea id="req-text" rows={6} value={text} onChange={(e) => setText(e.target.value)}
              className="mt-2 w-full bg-black/35 border border-white/12 rounded-xl px-4 py-3.5 leading-relaxed" />
            <p className="text-white/45 text-sm mt-3">Requester identity and date come from inbox data, never from the LLM.</p>
            <button onClick={analyse} disabled={busy || !text.trim()}
              className="mt-6 w-full py-4 rounded-full bg-white text-black font-semibold disabled:opacity-40 hover:bg-cyan2 transition">
              {busy ? "Analysing…" : "Analyse request →"}
            </button>
          </div>
        </div>
      )}
    </Shell>
  );
}
