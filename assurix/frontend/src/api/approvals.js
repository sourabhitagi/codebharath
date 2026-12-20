import { apiFetch, post } from "./client.js";
import { mock } from "./mockStore.js";
export const getInbox = (role) => apiFetch(`/inbox?role=${encodeURIComponent(role)}`, {}, () => mock.inbox(role));
export const completeStep = (requestId, stepKey, actor) =>
  apiFetch(`/steps/${stepKey}/complete`, post({ actor }), () => mock.act(requestId, stepKey, "complete", actor));
export const approveStep = (requestId, stepKey, actor, reason) =>
  apiFetch(`/steps/${stepKey}/approve`, post({ actor, reason }), () => mock.act(requestId, stepKey, "approve", actor, reason));
export const rejectStep = (requestId, stepKey, actor, reason) =>
  apiFetch(`/steps/${stepKey}/reject`, post({ actor, reason }), () => mock.act(requestId, stepKey, "reject", actor, reason));
export const requestChanges = (requestId, stepKey, actor, reason) =>
  apiFetch(`/steps/${stepKey}/request-changes`, post({ actor, reason }), () => mock.act(requestId, stepKey, "reject", actor, reason));
