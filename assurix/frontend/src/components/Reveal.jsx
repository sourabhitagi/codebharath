import { motion, useReducedMotion } from "framer-motion";
// Fade/translate-up reveal with stagger, ease-out cubic.
export default function Reveal({ children, delay = 0, className = "", y = 28, x = 0 }) {
  const reduce = useReducedMotion();
  return (
    <motion.div className={className}
      initial={reduce ? false : { opacity: 0, y, x }}
      whileInView={{ opacity: 1, y: 0, x: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }}>
      {children}
    </motion.div>
  );
}
export function SectionHead({ kicker, title, sub }) {
  return (
    <div className="max-w-3xl">
      <Reveal><p className="font-mono text-[11px] tracking-[0.3em] text-cyan2 uppercase">{kicker}</p></Reveal>
      <Reveal delay={0.08}><h2 className="font-display text-4xl md:text-6xl font-bold tracking-tight mt-4 leading-[1.02]">{title}</h2></Reveal>
      {sub && <Reveal delay={0.16}><p className="text-white/60 text-lg mt-5 leading-relaxed">{sub}</p></Reveal>}
    </div>
  );
}
