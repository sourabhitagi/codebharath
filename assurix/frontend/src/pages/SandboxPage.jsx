import Shell from "./Shell.jsx";
import { SandboxPanel } from "../components/sections/Proof.jsx";
export default function SandboxPage() {
  return (
    <Shell kicker="App · /sandbox" title="What-if Sandbox">
      <SandboxPanel />
      <p className="text-white/50 mt-6 max-w-3xl">Simulation only — POST /sandbox/evaluate reuses the same evaluate_policy() as real requests and writes no request, step, approval, audit entry or tool call.</p>
    </Shell>
  );
}
