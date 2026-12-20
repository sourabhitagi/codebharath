import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Shell from "./Shell.jsx";
import { Empty, ErrorState } from "../components/States.jsx";
import { createRequest } from "../api/requests.js";
import { VENDORS } from "../mock/data.js";

export default function Confirmation() {
  const navigate = useNavigate();
  const stored = useMemo(() => { try { return JSON.parse(sessionStorage.getItem("assurix-parse")); } catch { return null; } }, []);
  const [fields, setFields] = useState(() => stored ? {
    item: stored.parsed.item, amount: stored.parsed.estimated_cost || "",
    vendor: stored.parsed.vendor, quotes: stored.parsed.quotes_mentioned,
  } : null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  if (!stored) return <Shell kicker="App · /confirm" title="Confirmation"><Empty title="Nothing to confirm yet" sub="Pick a request in the inbox and analyse it first." /><Link to="/inbox" className="inline-block mt-6 px-6 py-3 rounded-full bg-white text-black font-semibold">Go to Inbox</Link></Shell>;

  const { preset, text, parsed } = stored;
  const branch = {
    policy_question: ["Answered from policy text (P-01)", "Purchases up to ₹25,000 need line-manager approval; there is no no-approval tier. No workflow created."],
    missing_info: ["Missing information", "Amount and vendor are unknown. ASSURIX asks instead of guessing — fill them in below to continue."],
    follow_up: ["Linked to R001", "This follow-up attaches to Rohan's original laptop request. No duplicate workflow created."],
  }[parsed.intent];

  const start = async () => {
    const amount = parseInt(String(fields.amount).replace(/[^\d]/g, ""));
    if (!amount) { setError({ message: "Amount is required before policy evaluation.", missing_fields: ["estimated_cost"] }); return; }
    setBusy(true); setError(null);
    try {
      const ctx = { ...preset, item: fields.item, amount, vendor: fields.vendor, quotes: parseInt(fields.quotes) || 0, quantity: parsed.quantity || preset.quantity || 1, intent: parsed.intent === "missing_info" ? "purchase" : parsed.intent };
      const record = await createRequest(ctx, text);
      navigate(`/requests/${encodeURIComponent(record?.id || ctx.id)}`);
    } catch (e) { setError(e); } finally { setBusy(false); }
  };

  return (
    <Shell kicker="App · /confirm" title="Extracted Details">
      {branch && (
        <div className="glass p-6 mb-6 border-l-4 !border-l-cyan2/70">
          <p className="font-mono text-[11px] tracking-widest text-cyan2 uppercase">Intent · {parsed.intent.replace("_", " ")}</p>
          <h2 className="font-display text-2xl font-semibold mt-2">{branch[0]}</h2>
          <p className="text-white/60 mt-2">{branch[1]}</p>
          {parsed.intent !== "missing_info" && <Link to="/inbox" className="inline-block mt-5 px-6 py-3 rounded-full bg-white text-black font-semibold">Back to Inbox</Link>}
        </div>
      )}
      {(!branch || parsed.intent === "missing_info") && (
        <div className="glass p-6 md:p-8 max-w-3xl">
          <p className="font-mono text-[11px] tracking-widest text-white/45">EDITABLE CHIPS · WORKFLOW STARTS ONLY AFTER YOU CONFIRM</p>
          <div className="flex flex-wrap gap-2 mt-5">
            {[`intent: ${parsed.intent}`, `requester: ${parsed.requester}`, `department: ${parsed.department}`, `urgent: ${parsed.urgent}`].map((c) => (
              <span key={c} className="font-mono text-[11px] px-3 py-1.5 rounded-full bg-indigo2/15 border border-indigo2/35">{c}</span>
            ))}
          </div>
          <div className="grid sm:grid-cols-2 gap-5 mt-7">
            <label className="text-sm text-white/60">Item<input value={fields.item} onChange={(e) => setFields({ ...fields, item: e.target.value })} className="mt-2 w-full bg-black/35 border border-white/12 rounded-lg px-3.5 py-2.5 text-white" /></label>
            <label className="text-sm text-white/60">Amount ₹<input inputMode="numeric" value={fields.amount} onChange={(e) => setFields({ ...fields, amount: e.target.value })} className="mt-2 w-full bg-black/35 border border-white/12 rounded-lg px-3.5 py-2.5 text-white" /></label>
            <label className="text-sm text-white/60">Vendor
              <select value={fields.vendor} onChange={(e) => setFields({ ...fields, vendor: e.target.value })} className="mt-2 w-full bg-black/40 border border-white/12 rounded-lg px-3.5 py-2.5 text-white">
                {Object.entries(VENDORS).map(([n, v]) => <option key={n} value={n}>{n} — {v.status.replace("_", " ")}</option>)}
              </select>
            </label>
            <label className="text-sm text-white/60">Quotes attached<input inputMode="numeric" value={fields.quotes} onChange={(e) => setFields({ ...fields, quotes: e.target.value })} className="mt-2 w-full bg-black/35 border border-white/12 rounded-lg px-3.5 py-2.5 text-white" /></label>
          </div>
          {error && <div className="mt-6"><ErrorState error={error} /></div>}
          <button onClick={start} disabled={busy} className="mt-8 w-full py-4 rounded-full bg-white text-black font-semibold disabled:opacity-40 hover:bg-cyan2 transition">
            {busy ? "Creating workflow…" : "Confirm fields & start workflow →"}
          </button>
        </div>
      )}
    </Shell>
  );
}
