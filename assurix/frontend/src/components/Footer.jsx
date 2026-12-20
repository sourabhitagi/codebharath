import { Link } from "react-router-dom";

const FOOTER_LINKS = [
  ["Product", "/#product"],
  ["How it works", "/#how"],
  ["Traps", "/#traps"],
  ["Sandbox", "/#sandbox"],
  ["Control", "/#control"],
  ["Analytics", "/#analytics"],
  ["Demo", "/inbox"],
];

export default function Footer() {
  return (
    <footer className="relative border-t border-white/12 bg-[#101114] text-[#F7F5F0]">
      <div className="mx-auto grid max-w-7xl gap-12 px-4 py-14 md:px-8 lg:grid-cols-[1.25fr_.75fr_.75fr]">
        <div>
          <Link to="/" className="font-display text-3xl font-semibold tracking-tight">
            ASSURIX<span className="text-[#8FCFB4]">.</span>
          </Link>
          <p className="mt-4 max-w-md leading-relaxed text-[#C9C6BE]">
            Intelligent workflow orchestration for enterprise operations.
          </p>
          <p className="mt-4 max-w-md font-display font-medium leading-relaxed text-white/88">
            AI reads and explains. Rules decide. Humans approve. The workflow engine executes.
          </p>
        </div>

        <nav aria-label="Footer">
          <p className="font-mono text-xs font-semibold uppercase tracking-[0.24em] text-[#9CC3D3]">Explore</p>
          <ul className="mt-5 grid grid-cols-2 gap-x-6 gap-y-3 text-[#D8D4CA] lg:grid-cols-1">
            {FOOTER_LINKS.map(([label, href]) => (
              <li key={label}>
                {href.startsWith("/#") ? (
                  <a href={href} className="transition hover:text-white">{label}</a>
                ) : (
                  <Link to={href} className="transition hover:text-white">{label}</Link>
                )}
              </li>
            ))}
          </ul>
        </nav>

        <div>
          <p className="font-mono text-xs font-semibold uppercase tracking-[0.24em] text-[#9CC3D3]">Meridian Components</p>
          <ul className="mt-5 space-y-3 text-[#D8D4CA]">
            <li>7 departments · 10 policies</li>
            <li>31 demo requests · 300 past cases</li>
            <li>Human authorisation · complete audit history</li>
          </ul>
          <Link to="/inbox" className="mt-7 inline-block rounded-full bg-[#F7F5F0] px-6 py-3 font-semibold text-[#101114] transition hover:scale-[1.03] hover:bg-white">
            Launch Demo
          </Link>
        </div>
      </div>
      <div className="border-t border-white/10">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-6 text-sm text-[#B8B4AA] md:flex-row md:items-center md:justify-between md:px-8">
          <p>Team CB26-009 · PS-02 · The Unseen Machinery</p>
          <p>Fictional Meridian Components starter-kit data only.</p>
        </div>
      </div>
    </footer>
  );
}
