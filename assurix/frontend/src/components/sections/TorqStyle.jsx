import Reveal from "../Reveal.jsx";
import { BgWord } from "../Atmosphere.jsx";

// Torq-style: trusted-by strip (Meridian departments), big quote, capability cards.
export function TrustedStrip() {
  const depts = ["Engineering", "IT", "Finance", "Procurement", "HR", "Operations", "Admin"];
  return (
    <section className="relative py-16 overflow-hidden">
      <div className="mx-auto max-w-7xl px-4 md:px-8 text-center">
        <Reveal><p className="font-mono text-[11px] tracking-[0.34em] text-white/45 uppercase">Built for every department at Meridian Components</p></Reveal>
        <div className="flex flex-wrap justify-center gap-x-12 gap-y-5 mt-9">
          {depts.map((d, i) => (
            <Reveal key={d} delay={i * 0.07}>
              <span className="font-display text-xl md:text-2xl font-semibold text-white/45 hover:text-white transition cursor-default">{d}</span>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

export function BigQuote() {
  return (
    <section className="section-light relative py-28 overflow-hidden">
      <BgWord className="top-2 left-0">PROOF</BgWord>
      <div className="relative mx-auto max-w-5xl px-4 md:px-8 text-center">
        <Reveal>
          <p className="font-display text-3xl md:text-5xl font-semibold leading-[1.15] tracking-tight">
            “The AI understood the email, but it did not approve the laptop. Rules selected the approver, a named human approved, and only then did the engine execute.”
          </p>
        </Reveal>
        <Reveal delay={0.15}>
          <p className="font-mono text-xs tracking-[0.28em] mt-8" style={{ color: "#4F46E5" }}>THE ASSURIX DEMO · R001 · ₹70,000 · PO WITH APPROVED_BY</p>
        </Reveal>
        <div className="grid sm:grid-cols-3 gap-5 mt-16 text-left">
          {[
            ["Identify the real intent", "AI agents extract item, amount, vendor and urgency from messy email — and ask instead of guessing when money is missing."],
            ["Investigate with policy", "Every request is checked against P-01…P-10 with a visible trace: which rule, which decision, which action."],
            ["Execute only after humans", "Quotes, budget, sequential approvals — then notify, email and PO fire with a named human on record."],
          ].map(([t, d], i) => (
            <Reveal key={t} delay={i * 0.1}>
              <div className="glass glass-hover p-7 h-full">
                <p className="font-mono text-sm" style={{ color: "#0891B2" }}>0{i + 1}</p>
                <h3 className="font-display text-2xl font-semibold mt-3">{t}</h3>
                <p className="mt-3 leading-relaxed" style={{ color: "#475069" }}>{d}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
