import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import Reveal, { SectionHead } from "../Reveal.jsx";
import { evaluateSandbox } from "../../api/sandbox.js";
import { ANALYTICS, TEAM, VENDORS, BUDGETS } from "../../mock/data.js";
import { BgWord, ParticleField, OrbitCore } from "../Atmosphere.jsx";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
gsap.registerPlugin(ScrollTrigger);

const inr = (n) => "₹" + Number(n || 0).toLocaleString("en-IN");

// Working what-if sandbox. Calls POST /sandbox/evaluate (mock fallback).
// Frontend displays only — policy logic lives in the API/mock backend.
export function SandboxPanel() {
  const [amount, setAmount] = useState(70000);
  const [vendor, setVendor] = useState("TechNova Systems");
  const [quotes, setQuotes] = useState(2);
  const [dept, setDept] = useState("Engineering");
  const [leave, setLeave] = useState(false);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    setBusy(true);
    const t = setTimeout(async () => {
      try {
        const r = await evaluateSandbox({
          id: "SANDBOX", requester: "Rohan Desai", dept, item: "Sandbox purchase",
          amount, vendor, quotes, urgent: false, approverOnLeave: leave,
          date: leave ? "2026-11-12" : "2026-12-02", sensitive: vendor === "DataSafe Analytics",
        });
        if (live) setResult(r);
      } finally { if (live) setBusy(false); }
    }, 180);
    return () => { live = false; clearTimeout(t); };
  }, [amount, vendor, quotes, dept, leave]);

  const amountStops = [24000, 70000, 210000, 620000];
  const amountIndex = Math.max(0, amountStops.indexOf(amount));
  const tierLabel = (a) => a === "Arjun Mehta" ? "Director" : a === "Lakshmi Iyer" ? "Finance Head" : a === "Shweta Pawar" ? "Delegate" : amount <= 25000 ? "Line Manager" : "Department Head";
  return (
    <div className="glass p-6 md:p-8">
      <div className="flex flex-wrap justify-between gap-3 items-center">
        <p className="font-mono text-xs font-semibold tracking-[0.22em] text-white/70 uppercase">What-if policy sandbox</p>
        <span className="font-mono text-xs font-semibold tracking-widest px-3 py-1.5 rounded-full border border-mint/50 text-mint">READ-ONLY · SAME evaluate_policy() · ZERO DATABASE WRITES</span>
      </div>
      <div className="grid lg:grid-cols-[1fr_1.25fr] gap-10 mt-8">
        <div>
          <div className="flex flex-wrap gap-2">
            {[24000, 70000, 210000, 620000].map((a) => (
              <button key={a} onClick={() => setAmount(a)} aria-pressed={amount === a}
                className={`font-mono text-sm px-4 py-2 rounded-full border transition ${amount === a ? "border-cyan2 text-cyan2 bg-cyan2/10" : "border-white/15 text-white/65 hover:border-white/40"}`}>
                {inr(a)}
              </button>
            ))}
          </div>
          <label className="block mt-7 text-sm text-white/75" htmlFor="sb-amount">Amount · <span className="text-white font-display text-xl">{inr(amount)}</span></label>
          <input id="sb-amount" type="range" min="0" max="3" step="1" value={amountIndex}
            onChange={(e) => setAmount(amountStops[+e.target.value])} className="w-full mt-3" aria-valuetext={inr(amount)} />
          <div className="mt-2 flex justify-between font-mono text-xs font-semibold text-white/65">
            {amountStops.map((stop) => <span key={stop}>{inr(stop)}</span>)}
          </div>
          <div className="grid grid-cols-2 gap-4 mt-6">
            <label className="text-sm text-white/75">Vendor
              <select value={vendor} onChange={(e) => setVendor(e.target.value)} className="mt-2 w-full bg-black/40 border border-white/12 rounded-lg px-3 py-2.5 text-white">
                {Object.entries(VENDORS).map(([n, v]) => <option key={n} value={n}>{n} — {v.status.replace("_", " ")}</option>)}
              </select>
            </label>
            <label className="text-sm text-white/75">Department
              <select value={dept} onChange={(e) => setDept(e.target.value)} className="mt-2 w-full bg-black/40 border border-white/12 rounded-lg px-3 py-2.5 text-white">
                {Object.keys(BUDGETS).map((d) => <option key={d}>{d}</option>)}
              </select>
            </label>
            <label className="text-sm text-white/75">Quotes attached
              <select value={quotes} onChange={(e) => setQuotes(+e.target.value)} className="mt-2 w-full bg-black/40 border border-white/12 rounded-lg px-3 py-2.5 text-white">
                {[0, 1, 2, 3].map((q) => <option key={q} value={q}>{q}</option>)}
              </select>
            </label>
            <button onClick={() => setLeave(!leave)} aria-pressed={leave}
              className={`self-end px-4 py-2.5 rounded-lg border text-sm transition ${leave ? "border-amber-300/60 text-amber-200 bg-amber-300/10" : "border-white/15 text-white/65"}`}>
              Approver on leave: {leave ? "ON (P-07)" : "OFF"}
            </button>
          </div>
        </div>
        <div aria-live="polite" className={busy ? "opacity-60 transition" : "transition"}>
          <p className="font-mono text-xs font-semibold tracking-[0.22em] text-white/70 uppercase">Required approver chain · P-01</p>
          <div className="flex flex-wrap items-center gap-2.5 mt-4 min-h-[52px]">
            <AnimatePresence mode="popLayout">
              {(Array.isArray(result?.approvers) ? result.approvers : []).map((a, i) => (
                <motion.span key={a} layout initial={{ opacity: 0, scale: 0.8, y: 12 }} animate={{ opacity: 1, scale: 1, y: 0 }} exit={{ opacity: 0, scale: 0.8 }}
                  transition={{ duration: 0.35, delay: i * 0.07 }}
                  className="flex items-center gap-2.5">
                  <span className="glass px-4 py-2.5 !rounded-full text-sm"><b className="text-cyan2 font-mono mr-2">{i + 1}</b>{a}<span className="text-white/65"> · {tierLabel(a)}</span></span>
                  <span className="text-cyan2">→</span>
                </motion.span>
              ))}
            </AnimatePresence>
            <span className="glass px-4 py-2.5 !rounded-full text-sm border-mint/40">PO · Divya Bhat</span>
          </div>
          {result && (
            <>
              <div className="grid grid-cols-3 gap-4 mt-7 max-sm:grid-cols-1">
                <div className="glass p-4"><p className="font-display text-3xl font-bold">{result.quotesRequired}</p><p className="font-mono text-xs font-semibold tracking-widest text-white/65 mt-1">QUOTES REQUIRED · P-02</p></div>
                <div className="glass p-4"><p className="font-display text-3xl font-bold">{inr(result.budgetAfter)}</p><p className="font-mono text-xs font-semibold tracking-widest text-white/65 mt-1">BUDGET LEFT · P-04 · {String(result.budgetStatus || "unknown").replace("_", " ")}</p></div>
                <div className="glass p-4"><p className="font-display text-3xl font-bold text-cyan2">~{result.expectedWaitHours}h</p><p className="font-mono text-xs font-semibold tracking-widest text-white/65 mt-1">EXPECTED WAIT · HISTORICAL MEDIANS</p></div>
              </div>
              <p className="mt-4 text-sm text-white/75">Vendor status: <b className={result.vendorStatus === "approved" ? "text-mint" : "text-red-300"}>{String(result.vendorStatus || "unknown").replace("_", " ")}</b> · P-03</p>
              {result.notes?.map((n) => <p key={n} className="font-mono text-xs text-amber-200 mt-2">{n}</p>)}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export function SandboxSection() {
  return (
    <section id="sandbox" className="section-light relative py-28 overflow-hidden">
      <BgWord className="top-2 left-0">WHAT-IF</BgWord>
      <div className="orb w-[440px] h-[440px] bg-indigo2/20 top-16 -left-32" />
      <div className="relative mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="06 · Standout — what-if sandbox" title={<>Change the amount.<br /><span className="grad-text">Watch policy react.</span></>}
          sub="Same evaluate_policy() as the real workflow, so simulation can never drift from production routing." />
        <Reveal delay={0.15} className="mt-14"><SandboxPanel /></Reveal>
      </div>
    </section>
  );
}

export function AnalyticsChart({ data = ANALYTICS }) {
  const max = Math.max(...data.steps.map((s) => s[1]));
  return (
    <div className="glass p-6 md:p-8">
      <div className="flex flex-wrap justify-between gap-3">
        <p className="font-mono text-xs font-semibold tracking-[0.22em] text-white/70 uppercase">Wait vs work · median hours per step</p>
        <span className="font-mono text-[11px] text-red-300">Finance: {data.financeOver48}% waited &gt;48h</span>
      </div>
      <div className="mt-7 space-y-4">
        {data.steps.map(([name, wait, work, hot], i) => (
          <div key={name} className="grid grid-cols-[150px_1fr_86px] max-sm:grid-cols-[104px_1fr_64px] items-center gap-4">
            <span className="text-sm text-white/70">{name}</span>
            <div className="h-3.5 rounded-full bg-white/[0.06] overflow-hidden flex">
              <motion.div className={`h-full rounded-full ${hot ? "bg-red-400 pulse-red" : "bg-gradient-to-r from-indigo2 to-cyan2"}`}
                initial={{ width: 0 }} whileInView={{ width: `${(wait / max) * 100}%` }} viewport={{ once: true }}
                transition={{ duration: 1.1, delay: i * 0.07, ease: [0.22, 1, 0.36, 1] }} />
            </div>
            <span className="font-mono text-xs text-white/60">{wait.toFixed(1)}h / {work}h</span>
          </div>
        ))}
      </div>
      <p className="text-white/55 mt-7 leading-relaxed"><b className="text-white">Suggested improvement:</b> {data.suggestion}</p>
    </div>
  );
}

export function AnalyticsSection() {
  return (
    <section id="analytics" className="relative py-28 overflow-hidden">
      <div className="grid-bg absolute inset-0 opacity-60" />
      <ParticleField density={60} />
      <BgWord className="bottom-0 right-0">61.8H</BgWord>
      <div className="mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="07 · Analytics" title={<>Where intent<br /><span className="grad-text">actually waits.</span></>}
          sub="Finance approval is the biggest internal bottleneck: 61.8h median wait for about 16 minutes of work." />
        <Reveal delay={0.15} className="mt-14"><AnalyticsChart /></Reveal>
      </div>
    </section>
  );
}

const DEMO = [
  "Select R001", "AI extracts laptop · ₹70,000 · TechNova", "User confirms fields", "Trap scan — clean",
  "Policy: P-01 dept head · P-02 two quotes · P-03 approved · P-04 within budget", "Workflow created",
  "Procurement marks 2 quotes received", "Budget check vs ₹3,80,000", "Ms Fernandes approves",
  "Notify · email · PO with approved_by", "Delivery confirmed · COMPLETED",
];

export function DemoSequence() {
  const scroller = useRef(null);
  const sectionRef = useRef(null);
  const trackRef = useRef(null);
  useEffect(() => {
    const mm = gsap.matchMedia();
    mm.add("(min-width: 900px) and (prefers-reduced-motion: no-preference)", () => {
      const track = trackRef.current;
      const dist = () => Math.max(0, track.scrollWidth - innerWidth + 80);
      gsap.to(track, {
        x: () => -dist(), ease: "none",
        scrollTrigger: { trigger: sectionRef.current, start: "top top", end: () => "+=" + dist(), scrub: 1, pin: true, anticipatePin: 1, invalidateOnRefresh: true },
      });
    });
    return () => mm.revert();
  }, []);
  return (
    <section id="demo" ref={sectionRef} className="section-light relative py-28 overflow-hidden">
      <ParticleField density={80} />
      <OrbitCore className="w-[560px] h-[560px] -right-40 -top-40 opacity-50" />
      <BgWord className="bottom-4 left-0">R001</BgWord>
      <div className="mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="08 · R001 demo sequence" title={<>Rohan's ₹70,000 laptop,<br /><span className="grad-text">11 steps to PO.</span></>} />
      </div>
      <div ref={scroller} className="relative mt-14 overflow-x-auto lg:overflow-visible no-scrollbar pb-4"><div ref={trackRef} className="flex gap-5 w-max px-4 md:px-[max(2rem,calc((100vw-80rem)/2+2rem))] will-change-transform">
        {DEMO.map((s, i) => (
          <Reveal key={s} delay={Math.min(i, 5) * 0.06} className="snap-start shrink-0">
            <div className="glass glass-hover p-6 w-[270px] h-[210px] flex flex-col">
              <p className="font-mono text-cyan2 text-sm">{String(i + 1).padStart(2, "0")} / 11</p>
              <p className="font-display text-xl font-semibold leading-snug mt-4">{s}</p>
              {i === DEMO.length - 1 && <span className="mt-auto font-mono text-[10px] tracking-widest text-mint">● COMPLETED · AUDIT SEALED</span>}
            </div>
          </Reveal>
        ))}
      </div></div>
      <div className="relative mx-auto max-w-7xl px-4 md:px-8">
        <Reveal><p className="font-display text-2xl md:text-3xl font-semibold mt-10 max-w-3xl">“The AI understood the email, but it did not approve the laptop.”</p></Reveal>
        <Reveal delay={0.1}><Link to="/inbox" className="inline-block mt-7 px-7 py-3.5 rounded-full bg-white text-black font-semibold hover:bg-cyan2 transition">Run R001 yourself →</Link></Reveal>
      </div>
    </section>
  );
}

const ARCH = [
  ["React Frontend", ":5173 · screens only, no policy logic"],
  ["FastAPI Backend", ":8000 · validation, roles, contracts"],
  ["AI Intake + RAG", "Sourabh · imported functions"],
  ["Policy Engine + State Machine", "Kiran · evaluate_policy()"],
  ["SQLite", "requests · steps · approvals · audit"],
  ["Mock Tools", ":9000 · notify · email · PO"],
];

export function Architecture() {
  return (
    <section className="relative py-28">
      <div className="mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="09 · Architecture" title={<>One monorepo.<br /><span className="grad-text">Four owners.</span></>}
          sub="Frontend asks, AI understands, backend decides and executes, data supplies the mock company, tests prove it." />
        <div className="mt-14 flex flex-col lg:flex-row lg:items-stretch gap-0">
          {ARCH.map(([t, d], i) => (
            <div key={t} className="flex flex-col lg:flex-row lg:flex-1 items-center">
              <Reveal delay={i * 0.1} className="w-full">
                <div className="glass glass-hover p-5 h-full text-center">
                  <p className="font-display font-semibold leading-snug">{t}</p>
                  <p className="font-mono text-[11px] text-white/50 mt-2 leading-relaxed">{d}</p>
                </div>
              </Reveal>
              {i < ARCH.length - 1 && (
                <motion.span aria-hidden="true" className="text-cyan2 text-xl px-1 py-1 rotate-90 lg:rotate-0"
                  initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} transition={{ delay: 0.25 + i * 0.12 }}>→</motion.span>
              )}
            </div>
          ))}
        </div>
        <Reveal delay={0.2}>
          <p className="text-white/50 mt-8 max-w-3xl">Key boundary: the LLM never writes workflow state, approves money, invents a policy, or calls the PO tool. Only backend services change state, and only after the required human approval.</p>
        </Reveal>
      </div>
    </section>
  );
}

export function Team() {
  return (
    <section className="section-light relative py-28 overflow-hidden">
      <div className="mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="10 · Team CB26-009" title={<>No orphan <span className="grad-text">modules.</span></>} />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5 mt-14">
          {TEAM.map((m, i) => (
            <Reveal key={m.name} delay={i * 0.1}>
              <div className="glass glass-hover p-6 h-full">
                <span className="w-12 h-12 rounded-full grid place-items-center font-mono text-xs bg-gradient-to-br from-indigo2 to-cyan2">
                  {m.name.split(" ").map((w) => w[0]).slice(0, 2).join("")}
                </span>
                <p className="font-mono text-[10px] tracking-[0.24em] text-cyan2 uppercase mt-5">{m.role}</p>
                <h3 className="font-display text-xl font-semibold mt-2">{m.name}</h3>
                <p className="text-white/55 text-sm mt-2 leading-relaxed">{m.desc}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
