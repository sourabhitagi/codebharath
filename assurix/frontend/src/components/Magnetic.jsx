import { useRef } from "react";
import { motion, useReducedMotion } from "framer-motion";
// Magnetic hover: element drifts toward the cursor, springs back on leave.
export default function Magnetic({ children, strength = 0.35 }) {
  const ref = useRef(null);
  const reduce = useReducedMotion();
  const move = (e) => {
    if (reduce || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    ref.current.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * strength}px, ${(e.clientY - r.top - r.height / 2) * strength}px)`;
  };
  const leave = () => { if (ref.current) ref.current.style.transform = ""; };
  return (
    <motion.span ref={ref} onMouseMove={move} onMouseLeave={leave}
      className="inline-block transition-transform duration-300 ease-out will-change-transform">
      {children}
    </motion.span>
  );
}
