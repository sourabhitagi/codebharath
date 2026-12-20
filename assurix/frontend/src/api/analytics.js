import { apiFetch } from "./client.js";
import { mock } from "./mockStore.js";
export const getBottlenecks = () => apiFetch("/analytics/bottlenecks", {}, () => mock.analytics());
