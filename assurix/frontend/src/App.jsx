import { useEffect } from "react";
import { Routes, Route, useLocation } from "react-router-dom";
import Lenis from "lenis";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";
import Landing from "./pages/Landing.jsx";
import Inbox from "./pages/Inbox.jsx";
import Confirmation from "./pages/Confirmation.jsx";
import Timeline from "./pages/Timeline.jsx";
import ApprovalInbox from "./pages/ApprovalInbox.jsx";
import SandboxPage from "./pages/SandboxPage.jsx";
import AnalyticsPage from "./pages/AnalyticsPage.jsx";
import SimpleApp from "./pages/SimpleApp.jsx";

gsap.registerPlugin(ScrollTrigger);

export default function App() {
  const { pathname, hash } = useLocation();
  // Lenis smooth scroll, synced with GSAP ScrollTrigger. Off for reduced motion.
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const lenis = new Lenis({ duration: 1.15, smoothWheel: true });
    lenis.on("scroll", ScrollTrigger.update);
    const raf = (time) => lenis.raf(time * 1000);
    gsap.ticker.add(raf);
    gsap.ticker.lagSmoothing(0);
    window.__lenis = lenis;
    return () => { gsap.ticker.remove(raf); lenis.destroy(); window.__lenis = null; };
  }, []);
  // Anchor navigation through Lenis (navbar section links).
  useEffect(() => {
    if (!hash) { window.__lenis?.scrollTo(0, { immediate: true }); return; }
    const el = document.querySelector(hash);
    if (el) window.__lenis ? window.__lenis.scrollTo(el, { offset: -90 }) : el.scrollIntoView({ behavior: "smooth" });
  }, [pathname, hash]);
  return (
    <div className="min-h-screen">
      <Navbar />
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/demo" element={<SimpleApp />} />
        <Route path="/app" element={<SimpleApp />} />
        <Route path="/inbox" element={<Inbox />} />
        <Route path="/confirm" element={<Confirmation />} />
        <Route path="/requests/:id" element={<Timeline />} />
        <Route path="/approvals" element={<ApprovalInbox />} />
        <Route path="/sandbox" element={<SandboxPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
      </Routes>
      <Footer />
    </div>
  );
}
