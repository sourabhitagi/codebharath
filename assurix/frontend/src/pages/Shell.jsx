import { Link, useLocation } from "react-router-dom";
const TABS = [["/inbox", "Inbox"], ["/approvals", "Approvals"], ["/sandbox", "Sandbox"], ["/analytics", "Analytics"]];
export default function Shell({ kicker, title, children }) {
  const { pathname } = useLocation();
  return (
    <main className="relative pt-36 pb-24 min-h-screen">
      <div className="orb w-[440px] h-[440px] bg-indigo2/20 -top-20 right-0" />
      <div className="relative mx-auto max-w-7xl px-4 md:px-8">
        <p className="font-mono text-[11px] tracking-[0.3em] text-cyan2 uppercase">{kicker}</p>
        <h1 className="font-display text-4xl md:text-6xl font-bold tracking-tight mt-4">{title}</h1>
        <nav className="flex flex-wrap gap-2.5 mt-9" aria-label="App screens">
          {TABS.map(([to, label]) => (
            <Link key={to} to={to} className={`px-5 py-2.5 rounded-full text-sm border transition ${pathname === to ? "bg-white text-black border-white font-semibold" : "border-white/15 text-white/65 hover:border-white/40"}`}>{label}</Link>
          ))}
        </nav>
        <div className="mt-10">{children}</div>
      </div>
    </main>
  );
}
