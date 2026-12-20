import { apiFetch, post } from "./client.js";
import { mock } from "./mockStore.js";
export const listRequests = () => apiFetch("/requests", {}, () => mock.listRequests());
export const parseRequest = (preset, text) =>
  apiFetch("/requests/parse", post({ text, requester: preset.requester, date: preset.date }), () => mock.parse(preset, text));
export const createRequest = (ctx, text) => apiFetch("/requests", post(ctx), () => mock.create(ctx, text));
export const getRequest = (id) => apiFetch(`/requests/${id}`, {}, () => mock.get(id));
export const getAudit = (id) => apiFetch(`/audit/${id}`, {}, () => mock.get(id)?.audit || []);
export const getPolicies = () => apiFetch("/policies", {}, () => mock.policies());
