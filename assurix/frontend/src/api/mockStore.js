// In-browser stand-in for the backend DB (mock mode only).
import { PRESETS, POLICIES, ANALYTICS } from "../mock/data.js";
import { buildSteps, policyResults, trapAlerts, parseRequest, evaluateSandbox } from "../mock/engine.js";

const KEY = "assurix-mock-requests-v1";
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
const save = (db) => localStorage.setItem(KEY, JSON.stringify(db));

export const mock = {
  listRequests: () => PRESETS.map((p) => ({ id: p.id, title: p.title, sub: p.sub, requester: p.requester, dept: p.dept, amount: p.amount, status: load()[p.id]?.status || "SUBMITTED" })),
  parse: (preset, text) => parseRequest(preset, text),
  create: (ctx, text) => {
    const built = buildSteps(ctx);
    const record = {
      id: ctx.id, ctx, text, status: built.status, steps: built.steps,
      policyTrace: policyResults(ctx), traps: trapAlerts(ctx, text), notes: built.notes,
      audit: [{ actor: "system", action: "Workflow created", policy: "P-10", at: ctx.date }],
      toolCalls: [],
    };
    const db = load(); db[ctx.id] = record; save(db);
    return record;
  },
  get: (id) => load()[id] || null,
  inbox: (role) => Object.values(load()).flatMap((r) =>
    r.steps.filter((s) => (s.status === "waiting" || s.status === "ready") && s.owner === role)
      .map((s) => ({ requestId: r.id, step: s, ctx: r.ctx }))),
  act: (requestId, stepKey, action, actor, reason) => {
    const db = load(); const r = db[requestId];
    if (!r) throw { error: "not_found", message: "Request not found.", missing_fields: [] };
    const step = r.steps.find((s) => s.key === stepKey);
    if (!step || step.owner !== actor)
      throw { error: "forbidden", message: `Only ${step?.owner} can act on this step.`, missing_fields: [] };
    if (action === "reject") {
      step.status = "rejected"; r.status = "REJECTED";
      r.audit.push({ actor, action: `Rejected: ${step.title}`, policy: "P-09/P-10", at: "now", reason });
    } else {
      step.status = "completed";
      r.audit.push({ actor, action: `${action === "complete" ? "Completed" : "Approved"}: ${step.title}`, policy: step.policies.join(", "), at: "now", reason });
      // advance sequence
      const next = r.steps.find((s) => s.status === "pending" || s.status === "waiting" || s.status === "ready");
      const remaining = r.steps.filter((s) => !["completed"].includes(s.status));
      if (remaining.length && remaining.every((s) => ["execute", "delivery"].includes(s.key))) {
        remaining.forEach((s) => (s.status = "completed"));
        r.status = "COMPLETED";
        r.toolCalls = [
          { tool: "POST /notify", result: "200 OK" },
          { tool: "POST /email", result: "200 OK" },
          { tool: "POST /po", result: `200 OK · PO-${r.id}-2026 · approved_by ${actor}` },
        ];
        r.audit.push({ actor: "workflow engine", action: "Mock tools executed, delivery confirmed, closed", policy: "P-09/P-10", at: "now" });
      } else if (next) {
        next.status = next.action === "complete" ? "ready" : "waiting";
        r.status = "WAITING_APPROVAL";
      }
    }
    db[requestId] = r; save(db);
    return r;
  },
  sandbox: (ctx) => evaluateSandbox(ctx),
  analytics: () => ANALYTICS,
  policies: () => POLICIES,
};
