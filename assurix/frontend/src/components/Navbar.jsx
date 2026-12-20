import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";

const LINKS = [
  ["Product", "product"],
  ["How it works", "how"],
  ["Traps", "traps"],
  ["Sandbox", "sandbox"],
  ["Control", "control"],
  ["Analytics", "analytics"],
  ["Demo", "demo"],
];

export default function Navbar() {
  const [progress, setProgress] = useState(0);
  const [active, setActive] = useState("");
  const [theme, setTheme] = useState("dark");
  const { pathname } = useLocation();

  useEffect(() => {
    const onScroll = () => {
      const root = document.documentElement;
      setProgress(root.scrollTop / Math.max(1, root.scrollHeight - root.clientHeight));
    };
    onScroll();
    addEventListener("scroll", onScroll, { passive: true });
    return () => removeEventListener("scroll", onScroll);
  }, [pathname]);

  useEffect(() => {
    if (pathname !== "/") {
      setTheme("dark");
      setActive("");
      return undefined;
    }

    let observer;
    let mutationObserver;
    const observeSections = () => {
      const sections = [...document.querySelectorAll("[data-nav-theme]")];
      if (!sections.length) return false;
      observer = new IntersectionObserver(
        (entries) => {
          const visible = entries
            .filter((entry) => entry.isIntersecting)
            .sort((a, b) => Math.abs(a.boundingClientRect.top) - Math.abs(b.boundingClientRect.top))[0];
          if (!visible) return;
          setTheme(visible.target.dataset.navTheme || "dark");
          if (visible.target.id) setActive(visible.target.id);
        },
        // A narrow band directly beneath the fixed navigation.
        { rootMargin: "-64px 0px -88% 0px", threshold: 0 }
      );
      sections.forEach((section) => observer.observe(section));
      return true;
    };
    // The landing loader mounts sections after the navbar on first entry.
    if (!observeSections()) {
      mutationObserver = new MutationObserver(() => {
        if (observeSections()) mutationObserver.disconnect();
      });
      mutationObserver.observe(document.body, { childList: true, subtree: true });
    }
    return () => {
      observer?.disconnect();
      mutationObserver?.disconnect();
    };
  }, [pathname]);

  const light = theme === "light" && pathname === "/";

  return (
    <header className="fixed inset-x-0 top-0 z-50">
      <div className={light ? "h-[2px] bg-black/10" : "h-[2px] bg-white/10"}>
        <div
          className="h-full bg-gradient-to-r from-[#5B7C99] via-[#2AA5B8] to-[#8FCFB4]"
          style={{ width: `${progress * 100}%` }}
        />
      </div>
      <nav className="mx-auto max-w-7xl px-4 md:px-8" aria-label="Primary">
        <div
          className={`mt-3 flex items-center justify-between gap-4 rounded-full border px-5 py-3 backdrop-blur-xl transition-colors duration-500 ${
            light
              ? "border-black/15 bg-[#F7F5F0]/90 text-[#17181C] shadow-[0_18px_48px_-24px_rgba(23,24,28,.45)]"
              : "border-white/20 bg-[#101114]/80 text-[#F7F5F0] shadow-[0_18px_48px_-24px_rgba(0,0,0,.9)]"
          }`}
        >
          <Link to="/" className="font-display text-lg font-bold tracking-wide">
            ASSURIX<span className="text-[#2E9E7B]">.</span>
          </Link>
          <div className={`hidden items-center gap-5 text-sm lg:flex xl:gap-7 ${light ? "text-[#454A54]" : "text-white/75"}`}>
            {LINKS.map(([label, id]) => (
              <a
                key={id}
                href={`/#${id}`}
                aria-current={active === id && pathname === "/" ? "true" : undefined}
                className={`transition hover:opacity-100 ${
                  active === id && pathname === "/"
                    ? light
                      ? "font-semibold text-[#17181C] underline decoration-[#2E9E7B] decoration-2 underline-offset-8"
                      : "font-semibold text-white underline decoration-[#8FCFB4] decoration-2 underline-offset-8"
                    : light
                      ? "hover:text-[#17181C]"
                      : "hover:text-white"
                }`}
              >
                {label}
              </a>
            ))}
          </div>
          <Link
            to="/inbox"
            className={`shrink-0 rounded-full px-5 py-2.5 text-sm font-semibold transition hover:scale-[1.04] ${
              light
                ? "bg-[#17181C] text-[#F7F5F0] shadow-[0_12px_30px_-14px_rgba(23,24,28,.8)]"
                : "bg-[#F7F5F0] text-[#101114] shadow-[0_12px_30px_-14px_rgba(247,245,240,.65)]"
            }`}
          >
            Launch Demo
          </Link>
        </div>
      </nav>
    </header>
  );
}
