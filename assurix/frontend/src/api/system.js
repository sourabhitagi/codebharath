import { apiFetch, post } from "./client.js";
import { nameOf } from "./adapter.js";
// P-06 demo control: run the SLA escalation scan with a simulated clock,
// entirely from the website. Escalation reroutes to delegate/manager;
// it never auto-approves.
export async function runEscalationScan(daysAhead = 3) {
  const now = new Date(Date.now() + daysAhead * 24 * 60 * 60 * 1000).toISOString();
  const data = await apiFetch(`/system/escalation-scan?now=${encodeURIComponent(now)}`, post({}), () => {
    throw { error: "unreachable", message: "Escalation scan needs the backend running.", missing_fields: [] };
  });
  return {
    ...data,
    rerouted: (data.rerouted || []).map((r) => ({
      ...r,
      fromName: nameOf(r.previous_owner_id),
      toName: nameOf(r.owner_id),
    })),
  };
}
export async function retryExecution(requestId) {
  const { normalizeDetail } = await import("./adapter.js");
  const data = await apiFetch(`/requests/${encodeURIComponent(requestId)}/retry-execution`, post({}), () => {
    throw { error: "unreachable", message: "Retry needs the backend running.", missing_fields: [] };
  });
  return normalizeDetail(data);
}
