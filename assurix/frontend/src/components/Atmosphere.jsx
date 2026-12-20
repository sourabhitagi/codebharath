import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";

// Preloader like the reference: brand letters + % counter + gradient bar.
export function Preloader() {
  const [pct, setPct] = useState(0);
  const [done, setDone] = useState(false);
  const reduce = useReducedMotion();
  useEffect(() => {
    if (reduce) { setDone(true); return; }
    const t0 = performance.now();
    let raf;
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / 1400);
      setPct(Math.round(100 * (1 - Math.pow(1 - p, 2))));
      if (p < 1) raf = requestAnimationFrame(tick);
      else setTimeout(() => setDone(true), 250);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [reduce]);
  return (
    <AnimatePresence>
      {!done && (
        <motion.div className="fixed inset-0 z-[100] bg-[#05060A] grid place-items-center"
          exit={{ y: "-100%" }} transition={{ duration: 0.7, ease: [0.76, 0, 0.24, 1] }}>
          <div className="text-center px-6">
            <p className="font-display font-bold tracking-[0.08em] text-4xl md:text-6xl">
              {"ASSURIX".split("").map((c, i) => (
                <motion.span key={i} className={`inline-block ${i < 4 ? "text-indigo-400" : "text-white"}`}
                  initial={{ opacity: 0, y: 26 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07, duration: 0.5 }}>
                  {c}
                </motion.span>
              ))}
            </p>
            <p className="font-mono text-[11px] tracking-[0.42em] text-white/45 mt-3">THE MACHINERY AWAITS</p>
            <div className="w-72 max-w-[80vw] mx-auto mt-9">
              <div className="flex justify-between font-mono text-[11px] tracking-widest">
                <span className="text-white/50">LOADING THE WORKFLOW</span>
                <span className="text-cyan2 font-semibold">{pct}%</span>
              </div>
              <div className="h-[3px] bg-white/10 rounded-full mt-2.5 overflow-hidden">
                <div className="h-full bg-gradient-to-r from-indigo2 via-cyan2 to-mint transition-[width] duration-100" style={{ width: `${pct}%` }} />
              </div>
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// Custom cursor: cyan ring + dot trailing the mouse (desktop, motion-safe).
export function CursorGlow() {
  const ring = useRef(null), dot = useRef(null);
  const reduce = useReducedMotion();
  useEffect(() => {
    if (reduce || matchMedia("(pointer: coarse)").matches) return;
    let x = -100, y = -100, rx = -100, ry = -100, raf;
    const move = (e) => { x = e.clientX; y = e.clientY; if (dot.current) dot.current.style.transform = `translate(${x - 3}px,${y - 3}px)`; };
    const loop = () => {
      rx += (x - rx) * 0.16; ry += (y - ry) * 0.16;
      if (ring.current) ring.current.style.transform = `translate(${rx - 19}px,${ry - 19}px)`;
      raf = requestAnimationFrame(loop);
    };
    addEventListener("mousemove", move, { passive: true });
    raf = requestAnimationFrame(loop);
    return () => { removeEventListener("mousemove", move); cancelAnimationFrame(raf); };
  }, [reduce]);
  if (reduce) return null;
  return (
    <>
      <div ref={ring} aria-hidden="true" className="fixed top-0 left-0 z-[90] w-[38px] h-[38px] rounded-full border border-cyan2/60 pointer-events-none hidden md:block" />
      <div ref={dot} aria-hidden="true" className="fixed top-0 left-0 z-[90] w-1.5 h-1.5 rounded-full bg-cyan2 pointer-events-none hidden md:block" />
    </>
  );
}

// Canvas particle starfield with slow drift + twinkle.
export function ParticleField({ density = 130, className = "" }) {
  const ref = useRef(null);
  const reduce = useReducedMotion();
  useEffect(() => {
    const canvas = ref.current; if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let w, h, raf, stars = [];
    const resize = () => {
      w = canvas.width = canvas.offsetWidth * devicePixelRatio;
      h = canvas.height = canvas.offsetHeight * devicePixelRatio;
      stars = Array.from({ length: density }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        r: (Math.random() * 1.6 + 0.4) * devicePixelRatio,
        s: (Math.random() * 0.22 + 0.05) * devicePixelRatio,
        tw: Math.random() * Math.PI * 2,
        c: ["#A5B4FC", "#67E8F9", "#ffffff", "#6EE7B7"][Math.floor(Math.random() * 4)],
      }));
    };
    resize(); addEventListener("resize", resize);
    const draw = (t) => {
      ctx.clearRect(0, 0, w, h);
      for (const st of stars) {
        st.y -= st.s; if (st.y < -4) { st.y = h + 4; st.x = Math.random() * w; }
        ctx.globalAlpha = 0.35 + 0.65 * Math.abs(Math.sin(t / 900 + st.tw));
        ctx.fillStyle = st.c;
        ctx.beginPath(); ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2); ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (!reduce) raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => { cancelAnimationFrame(raf); removeEventListener("resize", resize); };
  }, [density, reduce]);
  return <canvas ref={ref} aria-hidden="true" className={`absolute inset-0 w-full h-full pointer-events-none ${className}`} />;
}

// Rotating orbit rings + glowing polyhedron core, like the reference hero.
export function OrbitCore({ className = "" }) {
  return (
    <div aria-hidden="true" className={`absolute pointer-events-none ${className}`} style={{ perspective: "1100px" }}>
      <div className="relative w-full h-full">
        <div className="orbit-ring border-indigo2/50" style={{ animationDuration: "26s" }} />
        <div className="orbit-ring border-cyan2/45" style={{ animationDuration: "19s", animationDirection: "reverse", transform: "rotateX(68deg) rotateY(14deg)" }} />
        <div className="orbit-ring border-mint/35" style={{ animationDuration: "34s", transform: "rotateX(74deg) rotateY(-20deg)" }} />
        <div className="absolute inset-0 grid place-items-center">
          <div className="core-poly w-[34%] aspect-square" />
        </div>
        <div className="absolute inset-[18%] rounded-full bg-indigo2/25 blur-[70px]" />
      </div>
    </div>
  );
}

// Giant outlined background word.
export function BgWord({ children, className = "" }) {
  return (
    <span aria-hidden="true"
      style={{ color: "transparent", WebkitTextStroke: "1.5px rgba(120,140,255,0.22)", zIndex: 0 }}
      className={`outline-word absolute font-display font-bold uppercase leading-none select-none pointer-events-none whitespace-nowrap ${className}`}>
      {children}
    </span>
  );
}

// Infinite marquee strip.
export function Marquee({ items }) {
  const row = [...items, ...items];
  return (
    <div aria-hidden="true" className="relative overflow-hidden border-y border-white/[0.07] bg-white/[0.015] py-5">
      <div className="marquee-track flex gap-10 w-max">
        {row.map((t, i) => (
          <span key={i} className="flex items-center gap-10 font-display font-semibold tracking-[0.14em] text-white/70 whitespace-nowrap">
            {t} <span className="w-1.5 h-1.5 rounded-full bg-cyan2 inline-block" />
          </span>
        ))}
      </div>
    </div>
  );
}
