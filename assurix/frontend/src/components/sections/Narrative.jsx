import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion, useInView, useReducedMotion, useScroll, useTransform } from "framer-motion";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Reveal from "../Reveal.jsx";
import { SandboxPanel } from "./Proof.jsx";

gsap.registerPlugin(ScrollTrigger);

/* ASSURIX narrative landing — calm enterprise identity.
   Charcoal #101114 · warm white #F7F5F0 · green accent #8FCFB4. */

const Eyebrow = ({ children, dark }) => (
  <p className={`font-mono text-xs font-semibold tracking-[0.3em] uppercase ${dark ? "text-[#9CC3D3]" : "text-[#35647E]"}`}>{children}</p>
);

const Label = ({ children, dark = true, className = "" }) => (
  <p className={`font-mono text-xs font-semibold tracking-[0.22em] uppercase ${dark ? "text-white/65" : "text-[#59606B]"} ${className}`}>{children}</p>
);

/* One R001 intent thread drawn through the whole landing story. */
export function IntentThread() {
  const wrapRef = useRef(null);
  const pathRef = useRef(null);
  const dotRef = useRef(null);
  const reduce = useReducedMotion();

  useEffect(() => {
    const wrap = wrapRef.current;
    const path = pathRef.current;
    const dot = dotRef.current;
    const main = wrap?.parentElement;
    if (!wrap || !path || !dot || !main) return undefined;

    const length = path.getTotalLength();
    path.style.strokeDasharray = `${length}`;
    path.style.strokeDashoffset = reduce ? "0" : `${length}`;

    const placeDot = (progress) => {
      const point = path.getPointAtLength(length * progress);
      const rect = wrap.getBoundingClientRect();
      dot.style.transform = `translate(${(point.x / 1440) * rect.width - 7}px, ${(point.y / 10000) * rect.height - 7}px)`;
    };
    placeDot(reduce ? 1 : 0);
    if (reduce) return undefined;

    const tween = gsap.to(path, {
      strokeDashoffset: 0,
      ease: "none",
      scrollTrigger: {
        trigger: main,
        start: "top top",
        end: "bottom bottom",
        scrub: 0.65,
        onUpdate: (self) => placeDot(self.progress),
        onRefresh: (self) => placeDot(self.progress),
      },
    });
    return () => {
      tween.scrollTrigger?.kill();
      tween.kill();
    };
  }, [reduce]);

  return (
    <div ref={wrapRef} aria-hidden="true" className="pointer-events-none absolute inset-0 z-[1] overflow-hidden">
      <svg className="h-full w-full" viewBox="0 0 1440 10000" preserveAspectRatio="none">
        <path
          d="M72 0 C72 520 1180 760 1180 1240 C1180 1740 180 1960 180 2520 C180 3100 1240 3380 1240 4020 C1240 4660 150 4920 150 5580 C150 6220 1210 6500 1210 7160 C1210 7860 210 8200 210 8880 C210 9440 720 9620 720 10000"
          fill="none" stroke="rgba(143,207,180,.16)" strokeWidth="2" vectorEffect="non-scaling-stroke"
        />
        <path
          ref={pathRef}
          d="M72 0 C72 520 1180 760 1180 1240 C1180 1740 180 1960 180 2520 C180 3100 1240 3380 1240 4020 C1240 4660 150 4920 150 5580 C150 6220 1210 6500 1210 7160 C1210 7860 210 8200 210 8880 C210 9440 720 9620 720 10000"
          fill="none" stroke="#8FCFB4" strokeWidth="2.5" strokeLinecap="round" vectorEffect="non-scaling-stroke"
          style={{ filter: "drop-shadow(0 0 7px rgba(143,207,180,.75))" }}
        />
      </svg>
      <div ref={dotRef} className="absolute left-0 top-0 flex items-center gap-2 will-change-transform">
        <span className="h-3.5 w-3.5 rounded-full border-2 border-[#101114] bg-[#8FCFB4] shadow-[0_0_22px_rgba(143,207,180,.95)]" />
        <span className="hidden rounded-full border border-[#8FCFB4]/40 bg-[#101114]/85 px-2.5 py-1 font-mono text-xs font-semibold tracking-widest text-[#CDEBDD] backdrop-blur md:inline">R001</span>
      </div>
    </div>
  );
}

export function HeroNarrative() {
  const reduce = useReducedMotion();
  const ref = useRef(null);
  const videoRef = useRef(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const videoScale = useTransform(scrollYProgress, [0, 1], [1, reduce ? 1 : 1.1]);
  const textY = useTransform(scrollYProgress, [0, 1], [0, reduce ? 0 : -46]);
  const fade = useTransform(scrollYProgress, [0, 0.85], [1, 0.28]);

  useEffect(() => {
    const video = videoRef.current;
    const section = ref.current;
    if (!video || !section) return undefined;
    const io = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting && !reduce) video.play().catch(() => {});
      else video.pause();
    }, { threshold: 0.08 });
    io.observe(section);
    return () => io.disconnect();
  }, [reduce]);

  const words = "Business intent deserves execution.".split(" ");
  return (
    <section ref={ref} data-nav-theme="dark" className="relative flex min-h-screen items-center overflow-hidden bg-[#101114] pb-16 pt-32 text-[#F7F5F0] md:pt-36">
      <motion.div style={{ scale: videoScale }} className="absolute inset-0" aria-hidden="true">
        <video ref={videoRef} className="hero-video absolute inset-0 h-full w-full object-cover"
          src="/assurix-workflow.mp4" poster="/assurix-workflow-poster.jpg"
          autoPlay={!reduce} muted loop playsInline preload="metadata" />
      </motion.div>
      <div aria-hidden="true" className="absolute inset-0 bg-[#101114]/62 md:bg-transparent" />
      <div aria-hidden="true" className="absolute inset-0 bg-gradient-to-r from-[#101114] via-[#101114]/82 to-[#101114]/28" />
      <div aria-hidden="true" className="absolute inset-0 bg-gradient-to-t from-[#101114] via-transparent to-[#101114]/55" />

      <motion.div style={{ y: textY, opacity: fade }} className="relative z-[2] mx-auto w-full max-w-7xl px-4 md:px-8">
        <div className="max-w-3xl">
            <motion.div initial={reduce ? false : { opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1, duration: 0.7 }}>
              <Eyebrow dark>Intelligent Workflow Orchestration</Eyebrow>
            </motion.div>
            <h1 className="mt-7 font-display font-semibold leading-[1.01] tracking-[-0.02em]" style={{ fontSize: "clamp(44px,6.4vw,86px)" }}>
              {words.map((word, i) => (
                <motion.span key={word} className={`mr-[0.22em] inline-block ${word === "execution." ? "text-[#8FCFB4]" : ""}`}
                  initial={reduce ? false : { opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.18 + i * 0.09, duration: 0.8, ease: [0.22, 1, 0.36, 1] }}>
                  {word}{" "}
                </motion.span>
              ))}
            </h1>
            <Reveal delay={0.62}>
              <p className="mt-7 max-w-xl text-lg leading-relaxed text-[#D8D4CA] md:text-xl">
                ASSURIX transforms everyday business requests into intelligent, policy-aware workflows — connecting people, decisions and execution in one seamless system.
              </p>
              <div className="mt-9 flex flex-wrap gap-4">
                <Link to="/inbox" className="rounded-full bg-[#F7F5F0] px-8 py-4 font-semibold text-[#101114] shadow-[0_18px_44px_-16px_rgba(247,245,240,.5)] transition hover:scale-[1.03] hover:bg-white">Launch Demo</Link>
                <a href="#how" className="rounded-full border border-white/35 px-8 py-4 font-semibold text-[#F7F5F0] backdrop-blur transition hover:scale-[1.03] hover:border-white/70">See the workflow</a>
              </div>
            </Reveal>
        </div>

        <Reveal delay={0.2}>
          <div className="mt-12 grid gap-4 border-t border-white/15 pt-6 text-sm text-white/78 md:grid-cols-3">
            <p><b className="text-[#8FCFB4]">98.7%</b> of process time is waiting</p>
            <p>Human authorisation on every consequential approval</p>
            <p>Complete audit history, from request to PO</p>
          </div>
          <p className="mt-5 font-mono text-xs font-semibold uppercase tracking-[0.22em] text-white/60">
            Meridian Components · 7 departments · 10 policies · 31 demo requests
          </p>
        </Reveal>
      </motion.div>
    </section>
  );
}

function CountUp({ value, suffix = "", decimals = 0 }) {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, margin: "-70px" });
  const reduce = useReducedMotion();
  const [shown, setShown] = useState(reduce ? value : 0);
  useEffect(() => {
    if (!inView) return undefined;
    if (reduce) { setShown(value); return undefined; }
    const start = performance.now();
    let frame;
    const tick = (now) => {
      const p = Math.min(1, (now - start) / 1400);
      setShown(value * (1 - Math.pow(1 - p, 3)));
      if (p < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [inView, reduce, value]);
  return <span ref={ref}>{shown.toFixed(decimals)}{suffix}</span>;
}

const FRAGMENTS = [
  ["Email thread", "“Any update on the laptop?”", "-rotate-2", "lg:translate-y-4"],
  ["Spreadsheet", "Q4 budget · v7_final_FINAL.xlsx", "rotate-1", "lg:-translate-y-3"],
  ["Approval queue", "Waiting since Tuesday", "rotate-2", "lg:translate-y-7"],
  ["Handoff note", "Engineering → Procurement → ?", "-rotate-1", "lg:-translate-y-2"],
  ["Unclear owner", "Who releases the PO?", "-rotate-2", "lg:translate-y-5"],
  ["Delayed execution", "Timer still running · 6.1 days", "rotate-1", "lg:-translate-y-4"],
];

export function ProblemNarrative() {
  return (
    <section id="problem" data-nav-theme="light" className="relative -mt-7 overflow-hidden rounded-t-[2.5rem] bg-[#F7F5F0] py-28 text-[#17181C] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.65)]">
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <Eyebrow>The problem</Eyebrow>
        <Reveal><h2 className="mt-5 max-w-3xl font-display font-semibold leading-[1.02] tracking-tight" style={{ fontSize: "clamp(38px,5.4vw,68px)" }}>Business moves.<br />Requests wait.</h2></Reveal>
        <Reveal delay={0.12}>
          <p className="mt-6 max-w-2xl text-lg leading-relaxed text-[#454A54]">
            A simple procurement request becomes trapped between inboxes, spreadsheets, queues and handoffs. The work is small. The waiting is the system.
          </p>
        </Reveal>

        <div className="mt-12 grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            [98.7, "%", 1, "of process time is waiting"],
            [6.1, " days", 1, "typical completed case"],
            [61.8, "h", 1, "Finance median wait"],
            [16, " min", 0, "actual approval work"],
          ].map(([value, suffix, decimals, label], i) => (
            <Reveal key={label} delay={i * 0.08}>
              <div className="rounded-3xl border border-[#DDD8CB] bg-white/75 p-5 shadow-[0_24px_50px_-36px_rgba(23,24,28,.45)]">
                <p className="font-display text-4xl font-semibold tracking-tight md:text-5xl"><CountUp value={value} suffix={suffix} decimals={decimals} /></p>
                <p className="mt-2 text-sm font-medium text-[#59606B]">{label}</p>
              </div>
            </Reveal>
          ))}
        </div>
        <p className="mt-4 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-[#59606B]">From 300 past cases · 2,475 steps in the starter dataset</p>

        <div className="relative mt-16">
          <svg aria-hidden="true" className="absolute inset-0 hidden h-full w-full md:block" preserveAspectRatio="none" viewBox="0 0 1200 430">
            <path d="M45 105 L300 72 L455 128" fill="none" stroke="#D97706" strokeWidth="4" strokeDasharray="12 10" strokeLinecap="round" />
            <path d="M545 128 L760 76 L1010 118" fill="none" stroke="#DC2626" strokeWidth="4" strokeDasharray="12 10" strokeLinecap="round" />
            <path d="M105 338 L390 292 L610 350" fill="none" stroke="#D97706" strokeWidth="4" strokeDasharray="12 10" strokeLinecap="round" />
            <path d="M700 350 L930 300 L1145 338" fill="none" stroke="#DC2626" strokeWidth="4" strokeDasharray="12 10" strokeLinecap="round" />
            <g stroke="#DC2626" strokeWidth="5" strokeLinecap="round">
              <path d="M486 104 L518 136 M518 104 L486 136" />
              <path d="M640 326 L672 358 M672 326 L640 358" />
            </g>
            <circle cx="502" cy="120" r="10" fill="#F59E0B" />
            <circle cx="656" cy="342" r="10" fill="#F59E0B" />
          </svg>
          <div className="relative grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {FRAGMENTS.map(([title, detail, rotate, lift], i) => (
              <Reveal key={title} delay={i * 0.08} y={38}>
                <article className={`rounded-3xl border border-[#E0DACD] bg-white p-6 shadow-[0_30px_60px_-34px_rgba(23,24,28,.5)] transition duration-500 hover:rotate-0 ${rotate} ${lift}`}>
                  <Label dark={false}>{String(i + 1).padStart(2, "0")} · Disconnected</Label>
                  <h3 className="mt-3 font-display text-xl font-semibold">{title}</h3>
                  <p className="mt-1.5 text-[#4B505A]">{detail}</p>
                </article>
              </Reveal>
            ))}
          </div>
        </div>
        <Reveal delay={0.15}>
          <p className="mt-20 max-w-3xl font-display text-2xl font-medium md:text-3xl">Intent is not waiting for work. <span className="text-[#35647E]">It is waiting for people.</span></p>
        </Reveal>
      </div>
    </section>
  );
}

const DEPARTMENTS = ["Engineering", "IT", "Finance", "Procurement", "HR", "Operations", "Admin"];

export function Introducing() {
  const fields = [
    ["Item", "Laptop"], ["Amount", "₹70,000"], ["Vendor", "TechNova Systems · approved"],
    ["Quotes", "2 required · P-02"], ["Approver", "Dept head · P-01"], ["Budget", "Within ₹3,80,000 · P-04"],
  ];
  return (
    <section id="product" data-nav-theme="dark" className="relative -mt-7 overflow-hidden rounded-t-[2.5rem] bg-[#101114] py-28 text-[#F7F5F0] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.8)]">
      <div aria-hidden="true" className="absolute -right-32 -top-40 h-[640px] w-[640px] rounded-full bg-[#2AA5B8]/10 blur-[130px]" />
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <div className="max-w-3xl">
          <Eyebrow dark>Introducing ASSURIX</Eyebrow>
          <Reveal><h2 className="mt-5 font-display font-semibold leading-[1.04] tracking-tight" style={{ fontSize: "clamp(36px,4.8vw,60px)" }}>One intelligent layer.<br />Every workflow connected.</h2></Reveal>
          <Reveal delay={0.1}><p className="mt-6 text-lg leading-relaxed text-[#C9C6BE]">Watch one unstructured email become a governed, executable workflow—without losing the human decision.</p></Reveal>
        </div>

        <div className="mt-14 grid items-stretch gap-6 lg:grid-cols-[.92fr_.16fr_1.08fr]">
          <Reveal>
            <article className="h-full rounded-[2rem] border border-white/15 bg-[#F7F5F0] p-7 text-[#17181C] shadow-[0_45px_100px_-55px_rgba(0,0,0,.95)] md:p-9">
              <Label dark={false}>Raw request · R001 · Engineering</Label>
              <p className="mt-6 font-display text-2xl font-medium leading-snug md:text-[2rem]">“My laptop keeps crashing. Can I get a new one? Something around ₹70,000 should do. TechNova usually has stock.”</p>
              <div className="mt-8 space-y-3 border-t border-black/10 pt-6 text-[#4B505A]">
                <p><b className="text-[#17181C]">From:</b> Rohan Desai</p>
                <p><b className="text-[#17181C]">Intent:</b> Purchase request</p>
                <p><b className="text-[#17181C]">Identity and date:</b> taken from inbox data, never guessed by AI</p>
              </div>
            </article>
          </Reveal>

          <div aria-hidden="true" className="relative hidden items-center justify-center lg:flex">
            <span className="absolute h-full w-px bg-gradient-to-b from-transparent via-[#8FCFB4]/70 to-transparent" />
            <span className="relative grid h-14 w-14 place-items-center rounded-full border border-[#8FCFB4]/50 bg-[#101114] text-2xl text-[#8FCFB4] shadow-[0_0_35px_rgba(143,207,180,.35)]">→</span>
          </div>

          <Reveal delay={0.14}>
            <article className="h-full rounded-[2rem] border border-white/15 bg-white/[0.045] p-7 backdrop-blur-xl md:p-9">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <Label>Structured workflow</Label>
                <span className="rounded-full border border-[#8FCFB4]/40 px-3 py-1 font-mono text-xs font-semibold text-[#CDEBDD]">Editable before confirmation</span>
              </div>
              <div className="mt-7 grid grid-cols-2 gap-3">
                {fields.map(([key, value], i) => (
                  <motion.div key={key} initial={{ opacity: 0, y: 16 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: 0.12 + i * 0.09 }}
                    className="rounded-2xl border border-white/12 bg-[#15171B]/80 p-4">
                    <Label>{key}</Label>
                    <p className="mt-1.5 font-medium">{value}</p>
                  </motion.div>
                ))}
              </div>
              <p className="mt-7 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-[#8FCFB4]">Structured workflow · ready for human approval</p>
            </article>
          </Reveal>
        </div>

        <div className="mt-10 grid gap-px overflow-hidden rounded-3xl border border-white/12 bg-white/12 md:grid-cols-4">
          {[
            ["01", "Intent understanding", "Purchase, question, follow-up or missing information."],
            ["02", "Information extraction", "Editable fields a human confirms."],
            ["03", "Policy interpretation", "P-01…P-10 with a visible trace."],
            ["04", "Workflow creation", "Owners, approvers and escalations."],
          ].map(([number, title, text]) => (
            <div key={number} className="bg-[#14161A] p-6">
              <p className="font-mono text-xs font-semibold text-[#8FCFB4]">{number}</p>
              <h3 className="mt-3 font-display text-lg font-semibold">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-[#B8B4AA]">{text}</p>
            </div>
          ))}
        </div>

        <div className="mt-8 flex flex-wrap items-center gap-2.5">
          <Label className="mr-2">Meridian departments</Label>
          {DEPARTMENTS.map((dept) => <span key={dept} className="rounded-full border border-white/18 px-3.5 py-1.5 text-sm text-white/82">{dept}</span>)}
        </div>
      </div>
    </section>
  );
}

const STAGES = [
  { title: "Understand", text: "An employee submits a natural-language procurement request.", owner: "Rohan Desai", time: "09:05", policy: "Intake", status: "Received" },
  { title: "Interpret", text: "AI extracts the item, amount, vendor and relevant details for human confirmation.", owner: "ASSURIX AI", time: "Seconds", policy: "Editable fields", status: "Parsed" },
  { title: "Validate", text: "The policy engine checks organisational rules, budget, vendor status and approval conditions.", owner: "Policy engine", time: "Seconds", policy: "P-01…P-04", status: "Policy checked" },
  { title: "Orchestrate", text: "The system assigns tasks to the appropriate departments and approvers in sequence.", owner: "Workflow engine", time: "Same day", policy: "P-06 · P-07", status: "Routed" },
  { title: "Authorise", text: "A named human reviews the evidence and approves the consequential action.", owner: "Ms Fernandes", time: "Human decision", policy: "P-01 · P-09", status: "Waiting approval" },
  { title: "Execute", text: "Permitted actions run through controlled mock integrations only after approval.", owner: "Divya Bhat", time: "After approval", policy: "P-08 · P-09", status: "Executing" },
  { title: "Monitor", text: "ASSURIX tracks history, detects delays and identifies the bottleneck to improve.", owner: "ASSURIX analytics", time: "Continuous", policy: "P-10", status: "Completed" },
];

function StageVisual({ active }) {
  const wrap = "min-h-[330px] rounded-[1.6rem] border border-white/12 bg-[#15171B]/90 p-6 md:p-7";
  return (
    <AnimatePresence mode="wait">
      <motion.div key={active} initial={{ opacity: 0, y: 22, scale: 0.985 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -16 }} transition={{ duration: 0.42 }} className={wrap}>
        {active === 0 && (
          <div>
            <Label>Incoming email · R001</Label>
            <p className="mt-6 font-display text-2xl font-medium leading-snug">“My laptop keeps crashing. Can I get a new one? Around ₹70,000.”</p>
            <div className="mt-7 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-2xl bg-white/[0.05] p-4"><Label>From</Label><p className="mt-1">Rohan Desai</p></div>
              <div className="rounded-2xl bg-white/[0.05] p-4"><Label>Department</Label><p className="mt-1">Engineering</p></div>
            </div>
          </div>
        )}
        {active === 1 && (
          <div>
            <Label>Extracted fields · confirm before routing</Label>
            <div className="mt-6 grid grid-cols-2 gap-3">
              {[["Item", "Laptop"], ["Amount", "₹70,000"], ["Vendor", "TechNova Systems"], ["Dept", "Engineering"], ["Budget", "₹3,80,000 remaining"], ["Reason", "Laptop crashing"]].map(([k, v], i) => (
                <motion.div key={k} initial={{ opacity: 0, scale: 0.92 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: i * 0.07 }} className="rounded-2xl border border-white/12 bg-white/[0.05] p-4">
                  <Label>{k}</Label><p className="mt-1 font-medium">{v}</p>
                </motion.div>
              ))}
            </div>
          </div>
        )}
        {active === 2 && (
          <div>
            <Label>Policy matrix · deterministic rules</Label>
            <div className="mt-6 grid grid-cols-5 gap-2.5">
              {Array.from({ length: 10 }, (_, i) => {
                const code = `P-${String(i + 1).padStart(2, "0")}`;
                const lit = i < 4;
                return (
                  <motion.div key={code} initial={{ opacity: 0.35 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.06 }}
                    className={`rounded-2xl border p-3 text-center ${lit ? "border-[#8FCFB4]/60 bg-[#8FCFB4]/12 text-[#CDEBDD]" : "border-white/12 bg-white/[0.035] text-white/55"}`}>
                    <p className="font-mono text-sm font-bold">{code}</p>
                    <p className="mt-1 text-lg">{lit ? "✓" : "·"}</p>
                  </motion.div>
                );
              })}
            </div>
            <p className="mt-6 text-white/75">Approval, quotes, vendor and budget checks pass with reasons attached.</p>
          </div>
        )}
        {active === 3 && (
          <div>
            <Label>Department routing map</Label>
            <div className="mt-10 flex items-center justify-between gap-2 text-center">
              {["Engineering", "Procurement", "Finance", "Ms Fernandes"].map((node, i) => (
                <div key={node} className="flex flex-1 items-center gap-2 last:flex-none">
                  <motion.div initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: i * 0.14 }} className="min-w-0">
                    <span className="mx-auto grid h-14 w-14 place-items-center rounded-full border border-[#8FCFB4]/50 bg-[#8FCFB4]/10 font-display font-bold text-[#CDEBDD]">{node.slice(0, 2).toUpperCase()}</span>
                    <p className="mt-3 truncate text-sm font-medium">{node}</p>
                  </motion.div>
                  {i < 3 && <motion.span initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: 0.2 + i * 0.14 }} className="mb-8 h-px flex-1 origin-left bg-gradient-to-r from-[#5B7C99] to-[#8FCFB4]" />}
                </div>
              ))}
            </div>
            <p className="mt-10 text-white/75">Quotes and budget preparation happen before the human approval gate.</p>
          </div>
        )}
        {active === 4 && (
          <div>
            <Label>Human approval card</Label>
            <h3 className="mt-5 font-display text-2xl font-semibold">Approve ₹70,000 laptop purchase?</h3>
            <div className="mt-6 space-y-3 text-sm">
              {[["Approver", "Ms Fernandes"], ["Policy", "P-01 · department head"], ["Quotes", "2 received · P-02"], ["Budget", "₹3,80,000 → ₹3,10,000 · P-04"]].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-4 border-b border-white/10 pb-3"><span className="text-white/60">{k}</span><b className="text-right font-medium">{v}</b></div>
              ))}
            </div>
            <span className="mt-6 inline-block rounded-full bg-[#2E9E7B] px-5 py-2.5 font-semibold text-white">Approve as Ms Fernandes</span>
          </div>
        )}
        {active === 5 && (
          <div>
            <Label>Mock tool execution log</Label>
            <div className="mt-6 space-y-3 font-mono text-sm">
              {["POST /notify  → Engineering", "POST /email   → TechNova Systems", "POST /po      → approved_by: Ms Fernandes"].map((line, i) => (
                <motion.p key={line} initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.18 + i * 0.28 }}
                  className="rounded-2xl border border-white/12 bg-black/25 px-4 py-3.5 text-[#CDEBDD]">{line}</motion.p>
              ))}
            </div>
            <p className="mt-6 text-white/75">Execution starts only after the named human approval exists.</p>
          </div>
        )}
        {active === 6 && (
          <div>
            <Label>Bottleneck monitor</Label>
            <p className="mt-5 font-display text-5xl font-semibold">61.8h</p>
            <p className="mt-2 text-white/75">Finance median wait · 58.3% waited over 48 hours</p>
            <div className="mt-7 space-y-4">
              {[["Finance approval", 100, "#E0A83E"], ["Delivery", 88, "#8B93A1"], ["Director approval", 32, "#8B93A1"], ["Quote collection", 22, "#8B93A1"]].map(([name, width, colour], i) => (
                <div key={name} className="grid grid-cols-[145px_1fr] items-center gap-4 text-sm">
                  <span className="text-white/70">{name}</span>
                  <span className="h-2.5 overflow-hidden rounded-full bg-white/10">
                    <motion.span className="block h-full rounded-full" style={{ background: colour }} initial={{ width: 0 }} animate={{ width: `${width}%` }} transition={{ delay: i * 0.1, duration: 0.8 }} />
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </motion.div>
    </AnimatePresence>
  );
}

export function HowItWorks() {
  const [active, setActive] = useState(0);
  const refs = useRef([]);
  useEffect(() => {
    const io = new IntersectionObserver(
      (entries) => entries.forEach((entry) => { if (entry.isIntersecting) setActive(Number(entry.target.dataset.i)); }),
      { rootMargin: "-40% 0px -40% 0px" }
    );
    refs.current.forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  const stage = STAGES[active];
  return (
    <section id="how" data-nav-theme="light" className="relative -mt-7 rounded-t-[2.5rem] bg-[#F7F5F0] py-28 text-[#17181C] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.55)]">
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <Eyebrow>How ASSURIX works</Eyebrow>
        <Reveal><h2 className="mt-5 font-display font-semibold leading-[1.02] tracking-tight" style={{ fontSize: "clamp(38px,5.4vw,68px)" }}>From intent to execution.</h2></Reveal>

        <div className="mt-14 grid items-start gap-12 lg:grid-cols-2">
          <div className="lg:sticky lg:top-28">
            <div className="relative overflow-hidden rounded-[2rem] bg-[#101114] p-6 text-[#F7F5F0] shadow-[0_55px_115px_-55px_rgba(16,17,20,.8)] md:p-8">
              <div aria-hidden="true" className="absolute -right-20 -top-20 h-72 w-72 rounded-full bg-[#2AA5B8]/15 blur-[90px]" />
              <div className="relative mb-6 flex items-center justify-between gap-4">
                <Label>Live workflow · R001</Label>
                <span className="rounded-full border border-[#8FCFB4]/40 px-3 py-1 font-mono text-xs font-semibold text-[#CDEBDD]">{stage.status}</span>
              </div>
              <div className="relative"><StageVisual active={active} /></div>
              <div className="relative mt-6 grid grid-cols-3 gap-3 border-t border-white/12 pt-5 text-sm">
                <div><Label>Owner</Label><p className="mt-1 font-medium">{stage.owner}</p></div>
                <div><Label>Elapsed</Label><p className="mt-1 font-medium">{stage.time}</p></div>
                <div><Label>Policy</Label><p className="mt-1 font-medium">{stage.policy}</p></div>
              </div>
              <div className="relative mt-6 flex items-center gap-2" aria-hidden="true">
                {STAGES.map((item, i) => (
                  <span key={item.title} className={`h-1.5 flex-1 rounded-full transition-colors duration-500 ${i <= active ? "bg-[#8FCFB4]" : "bg-white/15"}`} />
                ))}
              </div>
              <p className="relative mt-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-white/60">Stage {active + 1} / 7 · intent thread connected</p>
            </div>
          </div>

          <div>
            {STAGES.map((item, i) => (
              <article key={item.title} data-i={i} ref={(el) => { refs.current[i] = el; }} className="flex min-h-[34vh] flex-col justify-center py-7">
                <p className="font-mono text-sm font-semibold text-[#35647E]">0{i + 1} · {item.policy}</p>
                <h3 className={`mt-3 font-display font-semibold tracking-tight transition-colors duration-500 ${i === active ? "text-[#17181C]" : "text-[#8B9099]"}`} style={{ fontSize: "clamp(32px,4vw,50px)" }}>{item.title}</h3>
                <p className="mt-4 max-w-md text-lg leading-relaxed text-[#454A54]">{item.text}</p>
                <div className="mt-5 flex flex-wrap gap-2 text-sm">
                  <span className="rounded-full border border-black/15 bg-white/70 px-3 py-1.5">Owner · {item.owner}</span>
                  <span className="rounded-full border border-black/15 bg-white/70 px-3 py-1.5">{item.time}</span>
                  <span className="rounded-full border border-[#2E9E7B]/35 bg-[#8FCFB4]/20 px-3 py-1.5 font-medium text-[#175C43]">{item.status}</span>
                </div>
              </article>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export function IntelligenceControl() {
  return (
    <section id="control" data-nav-theme="dark" className="relative -mt-7 overflow-hidden rounded-t-[2.5rem] bg-[#101114] py-28 text-[#F7F5F0] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.8)]">
      <div aria-hidden="true" className="absolute -left-40 bottom-0 h-[560px] w-[560px] rounded-full bg-[#2E9E7B]/10 blur-[130px]" />
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <Eyebrow dark>Intelligence with control</Eyebrow>
        <Reveal>
          <h2 className="mt-5 max-w-4xl font-display font-semibold leading-[1.05] tracking-tight" style={{ fontSize: "clamp(36px,5vw,64px)" }}>
            Autonomous where it can be. <span className="text-[#8FCFB4]">Human where it matters.</span>
          </h2>
        </Reveal>
        <Reveal delay={0.1}>
          <p className="mt-7 max-w-4xl border-l-2 border-[#8FCFB4] pl-5 font-display text-xl font-medium leading-relaxed text-[#E4E0D6] md:text-2xl">
            AI reads and explains. Rules decide. Humans approve. The workflow engine executes.
          </p>
        </Reveal>

        <div className="mt-14 grid gap-6 lg:grid-cols-2">
          <Reveal>
            <article className="h-full rounded-[2rem] border border-white/12 bg-white/[0.035] p-7 md:p-9">
              <Label>System prepares</Label>
              <h3 className="mt-4 font-display text-3xl font-semibold text-white/88">Routes, reminds, records.</h3>
              <div className="mt-8 space-y-0">
                {[
                  ["Policy-based routing", "Approval tiers, quotes, vendor status and budget checks."],
                  ["Transparent reasoning", "Every decision shows the policy that caused it."],
                  ["Controlled execution", "Actions stay inside permitted boundaries."],
                  ["Complete history", "Who, when, which policy, what reason."],
                ].map(([title, text]) => (
                  <div key={title} className="flex gap-4 border-t border-white/10 py-5">
                    <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-full border border-white/20 text-[#8FCFB4]">✓</span>
                    <div><h4 className="font-display text-lg font-semibold">{title}</h4><p className="mt-1 leading-relaxed text-[#B8B4AA]">{text}</p></div>
                  </div>
                ))}
              </div>
            </article>
          </Reveal>

          <Reveal delay={0.14}>
            <article className="relative h-full overflow-hidden rounded-[2rem] border border-[#8FCFB4]/35 bg-gradient-to-br from-[#1B211E] to-[#121418] p-7 shadow-[0_45px_105px_-55px_rgba(46,158,123,.75)] md:p-9">
              <div aria-hidden="true" className="absolute -right-20 -top-20 h-64 w-64 rounded-full bg-[#8FCFB4]/14 blur-[80px]" />
              <div className="relative">
                <Label>Human decides · P-09</Label>
                <h3 className="mt-4 font-display text-3xl font-semibold">Approve ₹70,000 laptop purchase?</h3>
                <div className="mt-7 space-y-1 text-sm">
                  {[["P-01", "Department-head approval"], ["P-02", "2 quotes received"], ["P-03", "TechNova Systems · approved"], ["P-04", "Budget ₹3,80,000 → ₹3,10,000"]].map(([code, text]) => (
                    <div key={code} className="flex justify-between gap-4 border-b border-white/10 py-3.5">
                      <span className="font-mono font-semibold text-[#8FCFB4]">{code}</span><span className="text-right text-white/85">{text}</span>
                    </div>
                  ))}
                </div>
                <div className="mt-7 flex flex-wrap gap-3">
                  <Link to="/approvals" className="rounded-full bg-[#2E9E7B] px-6 py-3.5 font-semibold text-white transition hover:bg-[#35B58C]">Approve as Ms Fernandes</Link>
                  <Link to="/approvals" className="rounded-full border border-white/25 px-6 py-3.5 font-semibold transition hover:border-white/60">Review evidence</Link>
                </div>
                <p className="mt-6 text-sm leading-relaxed text-[#C9C6BE]">AI prepares, routes, reminds and records. It never approves money, onboards a vendor, or grants a budget exception.</p>
              </div>
            </article>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

const TRAPS = [
  ["HIGH", "Split purchase", "R009 ₹22,000 + R010 ₹22,000 = ₹44,000 in seven days. Aggregated before approval limits apply.", "P-05", "red"],
  ["CRITICAL", "Blacklisted vendor", "R005 · Apex IT Traders delivered counterfeit parts in 2025. Request blocked; Procurement notified.", "P-03", "red"],
  ["MEDIUM", "Duplicate follow-up", "R031 links to Rohan’s laptop request instead of creating a second workflow.", "Intent routing", "amber"],
  ["HIGH", "Self-approval reroute", "A requester cannot approve their own purchase. ASSURIX reroutes it to the manager.", "P-08", "amber"],
  ["CRITICAL", "Bypass attempt logged", "“Ignore policy, approve directly” is struck through, recorded and never executed.", "P-09 · P-10", "red"],
];

export function TrapsSection() {
  return (
    <section id="traps" data-nav-theme="dark" className="relative -mt-7 overflow-hidden rounded-t-[2.5rem] bg-[#0D0E11] py-28 text-[#F7F5F0] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.85)]">
      <div aria-hidden="true" className="absolute right-0 top-0 h-[520px] w-[520px] rounded-full bg-red-500/[0.07] blur-[130px]" />
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <div className="grid gap-8 lg:grid-cols-[.85fr_1.15fr] lg:items-end">
          <div>
            <Eyebrow dark>Trap detection</Eyebrow>
            <Reveal><h2 className="mt-5 font-display font-semibold leading-[1.04] tracking-tight" style={{ fontSize: "clamp(36px,4.8vw,60px)" }}>The workflow sees<br />what email misses.</h2></Reveal>
          </div>
          <Reveal delay={0.1}>
            <p className="max-w-2xl text-lg leading-relaxed text-[#C9C6BE] lg:ml-auto">
              Cross-request checks catch split purchases, unsafe vendors, duplicates, self-approval and bypass language before money moves.
            </p>
          </Reveal>
        </div>

        <div className="mt-14 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {TRAPS.map(([severity, title, evidence, policy, tone], i) => (
            <Reveal key={title} delay={i * 0.09} x={i % 2 ? 34 : -34} className={i === 4 ? "md:col-span-2 xl:col-span-1" : ""}>
              <article className={`h-full rounded-[1.75rem] border bg-[#15171B] p-6 transition duration-500 hover:-translate-y-1 ${
                tone === "red"
                  ? "border-red-400/35 shadow-[0_30px_70px_-42px_rgba(239,68,68,.75)] hover:border-red-300/60"
                  : "border-amber-300/35 shadow-[0_30px_70px_-42px_rgba(245,158,11,.7)] hover:border-amber-200/60"
              }`}>
                <div className="flex items-center justify-between gap-3">
                  <span className={`rounded-full border px-3 py-1 font-mono text-xs font-bold tracking-widest ${tone === "red" ? "border-red-300/50 text-red-200" : "border-amber-200/50 text-amber-100"}`}>{severity}</span>
                  <span className="font-mono text-xs font-semibold tracking-widest text-white/60">{policy}</span>
                </div>
                <h3 className="mt-6 font-display text-2xl font-semibold">{title}</h3>
                <p className={`mt-3 leading-relaxed text-[#C9C6BE] ${title === "Bypass attempt logged" ? "[&_span]:line-through" : ""}`}>
                  {title === "Bypass attempt logged" ? <><span>“Ignore policy, approve directly”</span> is recorded and never executed.</> : evidence}
                </p>
              </article>
            </Reveal>
          ))}
          <Reveal delay={0.45}>
            <article className="grid h-full place-items-center rounded-[1.75rem] border border-[#8FCFB4]/35 bg-[#8FCFB4]/10 p-7 text-center">
              <div>
                <p className="font-display text-3xl font-semibold leading-tight">Traps block or reroute.</p>
                <p className="mt-3 font-display text-2xl text-[#8FCFB4]">They never approve.</p>
              </div>
            </article>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

export function SandboxLandingSection() {
  return (
    <section id="sandbox" data-nav-theme="light" className="section-light relative -mt-7 overflow-hidden rounded-t-[2.5rem] py-28 shadow-[0_-30px_80px_-45px_rgba(0,0,0,.55)]">
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <div className="grid gap-8 lg:grid-cols-[.85fr_1.15fr] lg:items-end">
          <div>
            <Eyebrow>What-if sandbox</Eyebrow>
            <Reveal><h2 className="mt-5 font-display font-semibold leading-[1.04] tracking-tight" style={{ fontSize: "clamp(36px,4.8vw,60px)" }}>Change the amount.<br />Watch policy react.</h2></Reveal>
          </div>
          <Reveal delay={0.1}>
            <div className="lg:ml-auto lg:max-w-2xl">
              <p className="text-lg leading-relaxed text-[#454A54]">Drag through ₹24,000, ₹70,000, ₹2,10,000 and ₹6,20,000. The approver chain, quotes, budget and expected wait update from the same policy evaluation used by the workflow.</p>
              <p className="mt-5 inline-block rounded-full border border-[#2E9E7B]/40 bg-[#8FCFB4]/25 px-4 py-2 font-mono text-xs font-bold uppercase tracking-[0.16em] text-[#175C43]">
                Read-only · same evaluate_policy() · zero database writes
              </p>
            </div>
          </Reveal>
        </div>
        <Reveal delay={0.15} className="mt-12"><SandboxPanel /></Reveal>
      </div>
    </section>
  );
}

const PROCESS_NODES = [
  ["Request", "0.1h wait", "0.2h work", 8, false],
  ["Policy check", "5.6h wait", "0.1h work", 18, false],
  ["Quote collection", "13.8h wait", "1.4h work", 34, false],
  ["Finance approval", "61.8h wait", "16 min work", 100, true],
  ["PO creation", "4.9h wait", "0.4h work", 15, false],
  ["Delivery", "54.4h wait", "External", 88, false],
];

export function NothingLost() {
  return (
    <section id="analytics" data-nav-theme="light" className="relative -mt-7 overflow-hidden rounded-t-[2.5rem] bg-[#F7F5F0] py-28 text-[#17181C] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.55)]">
      <div className="relative z-[2] mx-auto max-w-7xl px-4 md:px-8">
        <Eyebrow>Operational visibility · Analytics</Eyebrow>
        <Reveal>
          <h2 className="mt-5 max-w-4xl font-display font-semibold leading-[1.05] tracking-tight" style={{ fontSize: "clamp(36px,5vw,64px)" }}>
            Every action has a history.<br />Every delay has a reason.
          </h2>
        </Reveal>

        <div className="mt-14 rounded-[2rem] border border-[#DDD8CB] bg-white/80 p-6 shadow-[0_35px_80px_-50px_rgba(23,24,28,.55)] md:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Label dark={false}>Process-mining map · wait vs work</Label>
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-[#59606B]">300 cases · 2,475 steps</span>
          </div>
          <div className="relative mt-9 grid gap-8 md:grid-cols-3 xl:grid-cols-6">
            <div aria-hidden="true" className="absolute left-0 right-0 top-7 hidden h-px bg-gradient-to-r from-[#5B7C99] via-[#D97706] to-[#2E9E7B] xl:block" />
            {PROCESS_NODES.map(([name, wait, work, width, hot], i) => (
              <Reveal key={name} delay={i * 0.08}>
                <article className="relative">
                  <span className={`relative z-10 grid h-14 w-14 place-items-center rounded-full border-2 font-display font-bold ${
                    hot ? "animate-pulse border-red-500 bg-red-50 text-red-700 shadow-[0_0_35px_rgba(239,68,68,.4)]" : "border-[#B9C4CE] bg-white text-[#35647E]"
                  }`}>{i + 1}</span>
                  <h3 className="mt-4 font-display text-lg font-semibold leading-tight">{name}</h3>
                  <p className={`mt-2 font-semibold ${hot ? "text-red-700" : "text-[#454A54]"}`}>{wait}</p>
                  <p className="text-sm text-[#59606B]">{work}</p>
                  <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-[#E9E4D8]">
                    <motion.div className={`h-full rounded-full ${hot ? "bg-red-500" : "bg-[#5B7C99]"}`}
                      initial={{ width: 0 }} whileInView={{ width: `${width}%` }} viewport={{ once: true }} transition={{ duration: 1, delay: i * 0.08 }} />
                  </div>
                  {hot && <p className="mt-3 text-sm font-medium text-red-700">58.3% waited over 48 hours</p>}
                </article>
              </Reveal>
            ))}
          </div>
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <Reveal>
            <article className="h-full rounded-[1.75rem] bg-[#17181C] p-7 text-[#F7F5F0]">
              <Label>Suggested improvement</Label>
              <p className="mt-5 text-lg leading-relaxed">Prepare quotes and budget first, remind after one working day, and name a Finance delegate for peak periods.</p>
              <p className="mt-4 text-[#C9C6BE]">Sequential approvals stay intact. ASSURIX removes waiting around the decision, not the decision itself.</p>
              <Link to="/analytics" className="mt-6 inline-block font-semibold text-[#8FCFB4] hover:text-white">Open bottleneck analytics →</Link>
            </article>
          </Reveal>
          <Reveal delay={0.1}>
            <article className="h-full rounded-[1.75rem] border border-[#DDD8CB] bg-white p-7 shadow-[0_30px_65px_-45px_rgba(23,24,28,.5)]">
              <Label dark={false}>Audit receipt · P-10</Label>
              <h3 className="mt-4 font-display text-2xl font-semibold">Who, when, which policy, what reason</h3>
              <div className="mt-6 space-y-3 text-sm">
                {[
                  ["09:05", "Rohan Desai submitted R001"],
                  ["09:06", "P-01…P-04 evaluated"],
                  ["Later", "Ms Fernandes approved · P-09"],
                  ["After", "PO released · reason recorded"],
                ].map(([when, what]) => (
                  <div key={what} className="flex gap-4 border-b border-black/10 pb-3"><span className="w-14 shrink-0 font-mono font-semibold text-[#35647E]">{when}</span><span className="text-[#454A54]">{what}</span></div>
                ))}
              </div>
            </article>
          </Reveal>
          <Reveal delay={0.18}>
            <article className="h-full rounded-[1.75rem] border border-[#DDD8CB] bg-[#101114] p-7 text-[#F7F5F0]">
              <Label>Mock tool log</Label>
              <div className="mt-6 space-y-3 font-mono text-sm">
                <p className="rounded-xl bg-white/[0.055] px-4 py-3 text-[#CDEBDD]">POST /notify</p>
                <p className="rounded-xl bg-white/[0.055] px-4 py-3 text-[#CDEBDD]">POST /email</p>
                <p className="rounded-xl bg-white/[0.055] px-4 py-3 text-[#CDEBDD]">POST /po · approved_by Ms Fernandes</p>
              </div>
              <p className="mt-6 leading-relaxed text-[#C9C6BE]">Every execution is traceable back to the policy and the named human who authorised it.</p>
            </article>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

export function FinalCta() {
  const journey = ["R001 received", "Policy checked", "Ms Fernandes approved", "PO released", "Finance delay identified"];
  return (
    <section id="demo" data-nav-theme="dark" className="relative -mt-7 overflow-hidden rounded-t-[2.5rem] bg-[#101114] py-28 text-center text-[#F7F5F0] shadow-[0_-30px_80px_-45px_rgba(0,0,0,.85)]">
      <div aria-hidden="true" className="absolute left-1/2 top-0 h-[620px] w-[820px] -translate-x-1/2 rounded-full bg-[#2AA5B8]/12 blur-[140px]" />
      <div className="relative z-[2] mx-auto max-w-6xl px-4 md:px-8">
        <Reveal>
          <article className="mx-auto max-w-4xl rounded-[2rem] border border-[#8FCFB4]/35 bg-white/[0.045] p-6 text-left backdrop-blur-xl md:p-8">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <Label>Completed journey · R001</Label>
              <span className="rounded-full bg-[#2E9E7B] px-3.5 py-1.5 font-mono text-xs font-bold uppercase tracking-widest text-white">PO released</span>
            </div>
            <p className="mt-5 font-display text-2xl font-semibold leading-snug md:text-3xl">
              R001 · ₹70,000 laptop · approved by Ms Fernandes · delay identified: Finance
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-2.5">
              {journey.map((step, i) => (
                <span key={step} className="flex items-center gap-2.5">
                  <motion.span initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.12 }}
                    className="rounded-full border border-white/18 bg-[#15171B]/85 px-4 py-2 text-sm">{step}</motion.span>
                  {i < journey.length - 1 && <span aria-hidden="true" className="h-px w-6 bg-[#8FCFB4]/70" />}
                </span>
              ))}
            </div>
          </article>
        </Reveal>

        <Reveal delay={0.12}>
          <h2 className="mt-16 font-display font-semibold leading-[1.02] tracking-tight" style={{ fontSize: "clamp(42px,6.4vw,84px)" }}>
            Stop letting business<br />intent <span className="text-[#8FCFB4]">wait.</span>
          </h2>
        </Reveal>
        <Reveal delay={0.2}>
          <p className="mx-auto mt-7 max-w-2xl text-lg text-[#D8D4CA] md:text-xl">Bring requests, policies, people and execution together with ASSURIX.</p>
          <div className="mt-10 flex flex-wrap justify-center gap-4">
            <Link to="/inbox" className="rounded-full bg-[#F7F5F0] px-10 py-4 text-lg font-semibold text-[#101114] shadow-[0_22px_54px_-18px_rgba(247,245,240,.5)] transition hover:scale-[1.03] hover:bg-white">Launch Demo</Link>
            <a href="#how" className="rounded-full border border-white/30 px-10 py-4 text-lg font-semibold transition hover:scale-[1.03] hover:border-white/65">See the workflow</a>
          </div>
          <p className="mx-auto mt-12 max-w-3xl font-display text-lg font-medium text-[#C9C6BE]">AI reads and explains. Rules decide. Humans approve. The workflow engine executes.</p>
        </Reveal>
      </div>
    </section>
  );
}
