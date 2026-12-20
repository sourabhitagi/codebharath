import { apiFetch, post } from "./client.js";
import { nameOf } from "./adapter.js";

// Simple-demo API: raw backend shapes, no mock fallback. If the backend is
// down the demo says so instead of pretending.
const noMock = () => { throw { error: "unreachable", message: "Backend unreachable. Start the full stack with scripts/run-all.ps1, then refresh.", missing_fields: [] }; };
export const getUsers = () => apiFetch("/users", {}, noMock);
export const getVendors = () => apiFetch("/vendors", {}, noMock);
export const getDepartments = () => apiFetch("/departments", {}, noMock);
export const listAllRequests = () => apiFetch("/requests", {}, noMock);
export const getDetail = (id) => apiFetch(`/requests/${encodeURIComponent(id)}`, {}, noMock);
export const getTasksFor = (userId) => apiFetch(`/inbox?user_id=${encodeURIComponent(userId)}`, {}, noMock);
export const parseText = (text, userId) =>
  apiFetch("/requests/parse", { ...post({ raw_text: text }), headers: { "X-User-Id": userId } }, noMock);
export const submitRequest = (form) =>
  apiFetch("/requests", {
    ...post({
      raw_text: form.text, intent: "purchase", item: form.item, quantity: form.quantity,
      estimated_cost: form.amount, vendor: form.vendor, reason: form.reason,
      ...(form.category === "Sensitive software" ? { item_category: "sensitive_software" } : {}),
    }),
    headers: { "X-User-Id": form.employeeId },
  }, noMock);
export const actOnStep = (step, action, actorId, reason) => {
  let body;
  if (action === "complete") {
    body = { actor_id: actorId, data: {} };
    if (step.key === "quote_collection") body.data = { quotes_received: step.quotesNeeded || 2 };
    if (step.key === "security_review") body.data = { outcome: "pass" };
    if (["vendor_onboarding", "vendor_finance"].includes(step.key)) {
      if (!window.confirm(step.key === "vendor_onboarding" ? "Have you verified the GST certificate, PAN and bank proof?" : "Confirm Finance review of the vendor?")) throw { message: "Review remains pending." };
      body.reason = reason || "Vendor documents verified";
      body.data = { outcome: "approved", documents_verified: true };
    }
  } else {
    body = { actor_id: actorId, reason };
  }
  return apiFetch(`/steps/${step.id}/${action}`, post(body), noMock);
};
export const resubmitRequest = (detail, form) =>
  apiFetch(`/requests/${encodeURIComponent(detail.request_id)}/resubmit`, {
    ...post({
      intent: "purchase", item: form.item, quantity: form.quantity,
      estimated_cost: form.amount, vendor: form.vendor, reason: form.reason,
    }),
    headers: { "X-User-Id": detail.request.requester_id },
  }, noMock);
export { nameOf };

export const resetDemo = () => apiFetch("/system/reset-demo", post({}), noMock);

export const getAllocation = (department, item) => apiFetch(`/allocation?department=${encodeURIComponent(department)}&item=${encodeURIComponent(item)}`, {}, noMock);
