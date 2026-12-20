import { apiFetch, post } from "./client.js";
import { mock } from "./mockStore.js";
import { normalizeDetail, normalizeStep, USER_IDS } from "./adapter.js";
import { getRequest } from "./requests.js";

export const getInbox = async (role) => {
  const userId = USER_IDS[role];
  const data = await apiFetch(`/inbox?user_id=${encodeURIComponent(userId || role)}`, {}, () => mock.inbox(role));
  if (!Array.isArray(data) || !data.length || !("owner_user_id" in data[0])) return data;
  const records = await Promise.all(data.map((s) => getRequest(s.request_id).catch(() => null)));
  return data.map((s, i) => ({
    requestId: s.request_id,
    step: normalizeStep(s),
    ctx: records[i]?.ctx || { requester: "", item: s.name, amount: 0, vendor: "" },
  }));
};
const stepIdOf = (stepKey) => {
  const m = String(stepKey).match(/:(\d+)$/);
  return m ? m[1] : null;
};
async function act(requestId, stepKey, action, actor, reason) {
  const stepId = stepIdOf(stepKey);
  if (!stepId) return mock.act(requestId, stepKey, action === "requestchanges" ? "reject" : action, actor, reason);
  const actor_id = USER_IDS[actor] || actor;
  let body = { actor_id, reason: reason || (action === "approve" ? "Approved after verification" : action === "reject" ? "Rejected after review" : "Changes requested") };
  if (action === "complete") {
    body = { actor_id };
    const key = String(stepKey).split(":")[0];
    if (key === "quote_collection") {
      const record = await getRequest(requestId);
      const required = record?.raw?.policy?.quotes_required ?? 2;
      const received = record?.raw?.request?.quotes_received ?? 0;
      body.data = { quotes_received: Math.max(1, required - received) };
    } else if (key === "security_review") body.data = { outcome: "pass" };
    else if (["vendor_onboarding", "vendor_finance"].includes(key)) {
      if (!window.confirm(key === "vendor_onboarding" ? "Have you verified the GST certificate, PAN and bank proof?" : "Confirm Finance review of the vendor?")) throw { message: "Review remains pending." };
      body.reason = reason || "Vendor documents verified";
      body.data = { outcome: "approved", documents_verified: true };
    }
    if (reason) body.reason = reason;
  }
  const data = await apiFetch(`/steps/${stepId}/${action}`, post(body), () =>
    mock.act(requestId, String(stepKey).split(":")[0], action === "requestchanges" ? "reject" : action, actor, reason));
  return normalizeDetail(data);
}
export const completeStep = (requestId, stepKey, actor, reason) => act(requestId, stepKey, "complete", actor, reason);
export const approveStep = (requestId, stepKey, actor, reason) => act(requestId, stepKey, "approve", actor, reason);
export const rejectStep = (requestId, stepKey, actor, reason) => act(requestId, stepKey, "reject", actor, reason);
export const requestChanges = (requestId, stepKey, actor, reason) => act(requestId, stepKey, "requestchanges", actor, reason);
