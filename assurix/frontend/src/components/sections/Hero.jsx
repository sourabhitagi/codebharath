import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion, useReducedMotion, useScroll, useTransform } from "framer-motion";
import Reveal, { SectionHead } from "../Reveal.jsx";
import Magnetic from "../Magnetic.jsx";
import { ParticleField, BgWord } from "../Atmosphere.jsx";
import { ANALYTICS } from "../../mock/data.js";

const HEADLINE = "From intent to execution. Without the waiting.".split(" ");

export function Hero() {
  const reduce = useReducedMotion();
  const sectionRef = useRef(null);
  const videoRef = useRef(null);
  const { scrollYProgress } = useScroll({ target: sectionRef, offset: ["start start", "end start"] });
  const videoY = useTransform(scrollYProgress, [0, 1], [0, reduce ? 0 : 90]);
  const textY = useTransform(scrollYProgress, [0, 1], [0, reduce ? 0 : -60]);
  const fade = useTransform(scrollYProgress, [0, 0.85], [1, 0.25]);

  // Respect reduced motion: hold on the poster frame instead of autoplaying.
  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    if (reduce) { v.pause(); v.removeAttribute("autoplay"); }
    else v.play().catch(() => { /* autoplay blocked: poster remains */ });
  }, [reduce]);

  return (
    <section ref={sectionRef} className="relative min-h-screen flex items-center overflow-hidden pt-36 pb-24">
      {/* Cinematic workflow video — full-bleed, edges blended into the page */}
      <motion.div style={{ y: videoY }} className="absolute inset-0" aria-hidden="true">
        <video ref={videoRef} className="hero-video absolute inset-0 w-full h-full object-cover"
          src="/assurix-workflow.mp4" poster="/assurix-workflow-poster.jpg"
          autoPlay={!reduce} muted loop playsInline preload="metadata" />
      </motion.div>
      {/* Readability + blend overlays */}
      <div aria-hidden="true" className="absolute inset-0 bg-gradient-to-r from-[#05070F] via-[#05070F]/72 to-transparent" />
      <div aria-hidden="true" className="absolute inset-0 bg-gradient-to-t from-[#07080C] via-transparent to-[#05070F]/70" />
      <div aria-hidden="true" className="orb orb-anim w-[520px] h-[520px] bg-indigo2/25 -top-40 -left-32" />
      <ParticleField density={70} />
      <BgWord className="bottom-0 left-0 opacity-70">ASSURIX</BgWord>

      <motion.div style={{ y: textY, opacity: fade }} className="relative mx-auto max-w-7xl px-4 md:px-8 w-full">
        <div className="max-w-3xl">
          <motion.p initial={reduce ? false : { opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15, duration: 0.7 }}
            className="inline-flex items-center gap-2.5 glass !rounded-full px-4 py-2 font-mono text-[10px] md:text-[11px] tracking-[0.32em] text-cyan-200 uppercase">
            <span className="relative flex w-2 h-2">
              <span className="absolute inline-flex w-full h-full rounded-full bg-mint opacity-70 animate-ping" />
              <span className="relative inline-flex w-2 h-2 rounded-full bg-mint" />
            </span>
            Intelligent Workflow Orchestration
          </motion.p>

          <h1 className="font-display font-bold tracking-[-0.02em] leading-[1.0] mt-7" style={{ fontSize: "clamp(44px,7.2vw,96px)" }}>
            {HEADLINE.map((w, i) => (
              <motion.span key={i} className={`inline-block mr-[0.24em] ${["execution.", "waiting."].includes(w) ? "grad-text" : ""}`}
                initial={reduce ? false : { opacity: 0, y: 44, filter: "blur(8px)" }}
                animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
                transition={{ delay: 0.25 + 0.08 * i, duration: 0.75, ease: [0.22, 1, 0.36, 1] }}>
                {w}{" "}
              </motion.span>
            ))}
          </h1>

          <Reveal delay={0.85}>
            <p className="text-white/70 text-lg md:text-xl leading-relaxed mt-7 max-w-xl">
              ASSURIX turns business requests into intelligent, policy-aware workflows — coordinating teams, managing approvals and getting work done with complete visibility.
            </p>
            <div className="flex flex-wrap items-center gap-4 mt-10">
              <Magnetic>
                <Link to="/inbox" className="inline-block px-9 py-4 rounded-full bg-gradient-to-r from-indigo2 to-cyan2 text-white font-semibold shadow-[0_18px_50px_-12px_rgba(34,211,238,.75)] hover:scale-[1.03] transition">
                  Launch Demo
                </Link>
              </Magnetic>
              <a href="#workflow" className="inline-block px-9 py-4 rounded-full glass font-semibold hover:border-cyan2/60 hover:scale-[1.03] transition">
                See how it works ↓
              </a>
            </div>
            <p className="font-mono text-[11px] tracking-[0.24em] text-white/40 uppercase mt-10">
              AI reads · Rules decide · Humans approve · Engine executes
            </p>
          </Reveal>
        </div>
      </motion.div>

      <a href="#problem" aria-label="Scroll down" className="absolute bottom-8 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2 text-white/50 hover:text-white transition">
        <span className="font-mono text-[10px] tracking-[0.34em] uppercase">Scroll</span>
        <span className="block w-[22px] h-[36px] rounded-full border border-white/30 p-1.5">
          <span className="block w-full h-2 rounded-full bg-cyan2 animate-bounce" />
        </span>
      </a>
    </section>
  );
}

function Counter({ value, suffix, label, delay }) {
  const ref = useRef(null);
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const el = ref.current; let raf;
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return; io.disconnect();
      const t0 = performance.now();
      const tick = (t) => { const p = Math.min(1, (t - t0) / 1600); setShown(value * (1 - Math.pow(1 - p, 3))); if (p < 1) raf = requestAnimationFrame(tick); };
      raf = requestAnimationFrame(tick);
    }, { threshold: 0.4 });
    io.observe(el);
    return () => { io.disconnect(); cancelAnimationFrame(raf); };
  }, [value]);
  const dec = String(value).includes(".") ? 1 : 0;
  return (
    <Reveal delay={delay}>
      <div ref={ref} className="glass glass-hover p-7">
        <p className="font-display text-5xl md:text-6xl font-bold tracking-tight">{shown.toFixed(dec)}<span className="text-cyan2 text-3xl">{suffix}</span></p>
        <p className="text-white/55 mt-3">{label}</p>
      </div>
    </Reveal>
  );
}

export function Problem() {
  return (
    <section id="problem" className="section-light relative py-28 overflow-hidden">
      <div className="grid-bg absolute inset-0 opacity-70" />
      <BgWord className="top-4 right-0">98.7%</BgWord>
      <div className="mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="01 · The problem" title={<>The work takes minutes.<br />The <span className="grad-text">waiting</span> takes days.</>}
          sub="Mined from 300 past cases and 2,475 workflow steps at fictional Meridian Components." />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5 mt-14">
          {ANALYTICS.stats.map((s, i) => <Counter key={s.label} {...s} delay={i * 0.1} />)}
        </div>
        <Reveal delay={0.2}>
          <p className="font-display text-2xl md:text-4xl font-semibold tracking-tight mt-14 max-w-3xl">
            Intent is not waiting for work. <span className="grad-text">It is waiting for people.</span>
          </p>
        </Reveal>
      </div>
    </section>
  );
}

const JSON_LINES = [
  "{", '  "intent": "purchase",', '  "item": "laptop",', '  "quantity": 1,',
  '  "estimated_cost": 70000,', '  "vendor": "TechNova Systems",',
  '  "reason": "current laptop crashing",', '  "urgent": false,',
  '  "quotes_mentioned": 0,', '  "missing_fields": []', "}",
];

export function AiReads() {
  const [chars, setChars] = useState(0);
  const ref = useRef(null);
  const full = JSON_LINES.join("\n");
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return; io.disconnect();
      const iv = setInterval(() => setChars((c) => { if (c >= full.length) { clearInterval(iv); return c; } return c + 3; }), 24);
    }, { threshold: 0.35 });
    io.observe(ref.current);
    return () => io.disconnect();
  }, [full.length]);
  return (
    <section className="relative py-28 overflow-hidden">
      <div className="orb w-[420px] h-[420px] bg-indigo2/20 top-10 right-0" />
      <div className="relative mx-auto max-w-7xl px-4 md:px-8">
        <SectionHead kicker="03 · The boundary" title={<>AI reads. <span className="grad-text">Rules decide.</span></>} />
        <div ref={ref} className="grid lg:grid-cols-2 gap-5 mt-14">
          <Reveal>
            <div className="glass p-7 h-full">
              <p className="font-mono text-[11px] tracking-widest text-white/45">MESSY HUMAN EMAIL</p>
              <p className="text-xl leading-relaxed mt-5 text-white/80">“Hi, my laptop keeps crashing 😩 can I get a new one? Something around 70k should do, TechNova usually has stock. Thanks, Rohan”</p>
              <p className="text-white/45 mt-6 text-sm">Identity and date come from inbox data — never from the LLM. Missing values stay empty; the system asks, never invents.</p>
            </div>
          </Reveal>
          <Reveal delay={0.12}>
            <div className="glass p-7 h-full font-mono text-sm leading-[1.85] text-indigo-100 whitespace-pre-wrap min-h-[280px]">
              {full.slice(0, chars)}<span className="caret text-cyan2">▍</span>
            </div>
          </Reveal>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5 mt-5">
          {[["AI Intake", "Understands language, extracts fields, explains."], ["Policy Rules", "Deterministic P-01…P-10. Thresholds never move."], ["Human Approval", "Named people authorise money and consequence."], ["Workflow Engine", "Executes steps, tools, SLA and audit."]].map(([t, d], i) => (
            <Reveal key={t} delay={i * 0.1}><div className="glass glass-hover p-6 h-full"><h3 className="font-display font-semibold text-lg">{t}</h3><p className="text-white/55 mt-2">{d}</p></div></Reveal>
          ))}
        </div>
        <Reveal delay={0.2}><p className="font-display text-2xl font-semibold mt-10">The AI never approves money.</p></Reveal>
      </div>
    </section>
  );
}
