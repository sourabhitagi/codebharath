import { apiFetch, post } from "./client.js";
import { mock } from "./mockStore.js";
import { normalizeDetail, normalizeParse, nameOf, USER_IDS } from "./adapter.js";

export const listRequests = async () => {
  const data = await apiFetch("/requests", {}, () => mock.listRequests());
  if (!Array.isArray(data) || !data.length || !("requester_id" in data[0])) return data;
  return data.map((r) => ({
    id: r.id, title: r.subject || r.item || r.id, sub: r.raw_text || "",
    requester: nameOf(r.requester_id), dept: r.department || "",
    amount: r.amount || 0, status: r.status,
  }));
};
export const parseRequest = async (preset, text) => {
  const unchanged = preset?.id?.startsWith("R") && text === preset.text;
  const body = unchanged ? { source_id: preset.id } : { raw_text: text };
  const options = { ...post(body), headers: USER_IDS[preset?.requester] ? { "X-User-Id": USER_IDS[preset.requester] } : {} };
  const data = await apiFetch("/requests/parse", options, () => mock.parse(preset, text));
  return data && "parsed_by" in data ? normalizeParse(data, preset) : data;
};
const confirmBody = (ctx, sourceId) => ({
  ...(sourceId ? { source_id: sourceId } : { raw_text: ctx.text }),
  intent: ["policy_question", "follow_up", "vendor_onboarding"].includes(ctx.intent) ? ctx.intent : "purchase",
  item: ctx.item, quantity: ctx.quantity || null, estimated_cost: ctx.amount,
  vendor: ctx.vendor, urgent: !!ctx.urgent,
  ...(ctx.urgent ? { urgent_reason: ctx.urgentReason || null } : {}),
  ...(ctx.sensitive ? { item_category: "sensitive_software" } : {}),
});
export const createRequest = async (ctx, text) => {
  const sourceId = /^R\d+$/.test(ctx.id || "") ? ctx.id : null;
  const options = { ...post(confirmBody(ctx, sourceId)), headers: USER_IDS[ctx.requester] ? { "X-User-Id": USER_IDS[ctx.requester] } : {} };
  const data = await apiFetch("/requests", options, () => mock.create(ctx, text));
  return normalizeDetail(data);
};
export const getRequest = async (id) => {
  const realId = id;
  try {
    const data = await apiFetch(`/requests/${encodeURIComponent(realId)}`, {}, () => mock.get(id));
    return normalizeDetail(data);
  } catch (e) {
    if (e?.error === "not_found") return mock.get(id);
    throw e;
  }
};
export const getAudit = (id) => apiFetch(`/audit/${encodeURIComponent(id)}`, {}, () => mock.get(id)?.audit || []);
export const getPolicies = () => apiFetch("/policies", {}, () => mock.policies());
