import { apiFetch, post } from "./client.js";
import { mock } from "./mockStore.js";
// Read-only: same evaluate_policy() as the real workflow, zero DB writes.
export const evaluateSandbox = (ctx) => apiFetch("/sandbox/evaluate", post(ctx), () => mock.sandbox(ctx));
