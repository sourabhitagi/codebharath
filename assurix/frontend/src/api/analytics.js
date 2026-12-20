import { apiFetch } from "./client.js";
import { mock } from "./mockStore.js";
export const getBottlenecks = async () => {
  const data = await apiFetch("/analytics/bottlenecks", {}, () => mock.analytics());
  if (!data || !data.global) return data;
  const finance = (data.steps || []).find((s) => /finance/i.test(s.step)) || {};
  return {
    stats: [
      { value: Math.round(data.global.wait_share * 1000) / 10, suffix: "%", label: "of process time is waiting" },
      { value: Math.round(data.global.median_case_days * 10) / 10, suffix: " days", label: "typical end-to-end case" },
      { value: Math.round((finance.median_wait_hours || 0) * 10) / 10, suffix: "h", label: "Finance median wait" },
      { value: Math.round(finance.median_work_minutes || 0), suffix: " min", label: "actual Finance approval work" },
    ],
    steps: [...(data.steps || [])]
      .sort((a, b) => b.median_wait_hours - a.median_wait_hours)
      .slice(0, 9)
      .map((s) => [s.step.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase()), Math.round(s.median_wait_hours * 10) / 10,
        Math.round(s.median_work_hours * 100) / 100, s.step === data.biggest_internal_bottleneck?.step]),
    financeOver48: Math.round((finance.over_48h_share || 0) * 1000) / 10,
    suggestion: (data.suggestions || []).join(" ") || "Complete preparation before Finance; approvals stay sequential (P-01).",
    live: data.live,
  };
};
