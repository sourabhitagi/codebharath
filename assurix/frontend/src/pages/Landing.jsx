import { useEffect, useLayoutEffect, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  HeroNarrative,
  IntentThread,
  ProblemNarrative,
  Introducing,
  HowItWorks,
  IntelligenceControl,
  TrapsSection,
  SandboxLandingSection,
  NothingLost,
  FinalCta,
} from "../components/sections/Narrative.jsx";

// Module state survives in-app navigation, but resets on a browser refresh.
// That gives Shadow the loader on refresh without replaying it every time he
// returns to the landing page from the demo screens.
let hasEnteredLanding = false;

function AssurixLoader({ progress, reduce }) {
  return (
    <motion.div
      role="status"
      aria-label="Loading ASSURIX"
      className="fixed inset-0 z-[100] grid place-items-center overflow-hidden bg-[#101114] text-[#F7F5F0]"
      exit={reduce ? { opacity: 0 } : { y: "-100%" }}
      transition={{ duration: reduce ? 0.2 : 0.72, ease: [0.76, 0, 0.24, 1] }}
    >
      <div
        aria-hidden="true"
        className="absolute h-[520px] w-[520px] rounded-full bg-[#2AA5B8]/10 blur-[130px]"
      />
      <div className="relative px-6 text-center">
        <p className="font-mono text-xs font-semibold uppercase tracking-[0.34em] text-[#9CC3D3]">
          Intelligent workflow orchestration
        </p>
        <h1 className="mt-5 font-display text-5xl font-semibold tracking-[0.08em] md:text-7xl">
          {"ASSURIX".split("").map((letter, index) => (
            <motion.span
              key={`${letter}-${index}`}
              className="inline-block"
              initial={reduce ? false : { opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.065, duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            >
              {letter}
            </motion.span>
          ))}
          <span className="text-[#8FCFB4]">.</span>
        </h1>

        <div className="mx-auto mt-10 w-72 max-w-[80vw]">
          <div className="flex items-center justify-between font-mono text-xs font-semibold uppercase tracking-[0.2em] text-white/65">
            <span>Preparing the workflow</span>
            <span className="text-[#8FCFB4]">{progress}%</span>
          </div>
          <div className="mt-3 h-px overflow-hidden bg-white/12">
            <div
              className="h-full bg-gradient-to-r from-[#5B7C99] via-[#2AA5B8] to-[#2E9E7B] transition-[width] duration-100 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div aria-hidden="true" className="mt-5 flex items-center justify-between">
            {["Request", "Policy", "People", "Execution"].map((label, index) => (
              <span key={label} className="flex items-center gap-2">
                <span
                  className={`h-1.5 w-1.5 rounded-full transition-colors duration-300 ${
                    progress >= (index + 1) * 25 ? "bg-[#8FC7B8]" : "bg-white/20"
                  }`}
                />
                <span className="hidden font-mono text-xs font-semibold uppercase tracking-[0.14em] text-white/60 sm:inline">
                  {label}
                </span>
              </span>
            ))}
          </div>
        </div>
      </div>
    </motion.div>
  );
}

export default function Landing() {
  const reduce = useReducedMotion();
  const [showLoader] = useState(() => !hasEnteredLanding);
  const [ready, setReady] = useState(() => hasEnteredLanding);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    hasEnteredLanding = true;
  }, []);

  useEffect(() => {
    if (!showLoader || ready) return undefined;

    const duration = reduce ? 450 : 1500;
    const startedAt = performance.now();
    let frame;

    const tick = (now) => {
      const elapsed = Math.min(1, (now - startedAt) / duration);
      const eased = 1 - Math.pow(1 - elapsed, 3);
      setProgress(Math.round(eased * 100));

      if (elapsed < 1) {
        frame = requestAnimationFrame(tick);
      } else {
        setReady(true);
      }
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [ready, reduce, showLoader]);

  useLayoutEffect(() => {
    if (!showLoader) return undefined;

    const root = document.documentElement;
    const body = document.body;
    const previousRootOverflow = root.style.overflow;
    const previousBodyOverflow = body.style.overflow;

    if ("scrollRestoration" in window.history) {
      window.history.scrollRestoration = "manual";
    }
    window.scrollTo(0, 0);
    window.__lenis?.scrollTo(0, { immediate: true });

    if (!ready) {
      root.style.overflow = "hidden";
      body.style.overflow = "hidden";
      window.__lenis?.stop();
    } else {
      root.style.overflow = previousRootOverflow;
      body.style.overflow = previousBodyOverflow;
      window.__lenis?.start();
      window.__lenis?.scrollTo(0, { immediate: true });
    }

    return () => {
      root.style.overflow = previousRootOverflow;
      body.style.overflow = previousBodyOverflow;
      window.__lenis?.start();
    };
  }, [ready, showLoader]);

  return (
    <>
      <AnimatePresence>
        {showLoader && !ready && <AssurixLoader progress={progress} reduce={reduce} />}
      </AnimatePresence>

      {ready ? (
        <main className="relative overflow-x-clip">
          <IntentThread />
          <HeroNarrative />
          <ProblemNarrative />
          <Introducing />
          <HowItWorks />
          <IntelligenceControl />
          <TrapsSection />
          <SandboxLandingSection />
          <NothingLost />
          <FinalCta />
        </main>
      ) : (
        <main aria-busy="true" className="min-h-screen bg-[#101114]" />
      )}
    </>
  );
}
