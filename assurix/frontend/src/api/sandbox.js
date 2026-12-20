import { apiFetch, post } from "./client.js";
import { mock } from "./mockStore.js";
import { nameOf } from "./adapter.js";
import { BUDGETS } from "../mock/data.js";
// Read-only: same policy engine as the real workflow, zero DB writes.
export const evaluateSandbox = async (ctx) => {
  const body = {
    amount: ctx.amount, vendor: ctx.vendor, department: ctx.dept,
    quote_count: ctx.quotes ?? ctx.quote_count ?? 0,
    approver_on_leave: !!(ctx.approverOnLeave ?? ctx.approver_on_leave),
  };
  const data = await apiFetch("/sandbox/evaluate", post(body), () => mock.sandbox(ctx));
  if (!data || !("quotes_required" in data)) return data;
  let remaining = BUDGETS[ctx.dept] ?? 0;
  try {
    const depts = await apiFetch("/departments", {}, () => null);
    const dept = Array.isArray(depts) ? depts.find((d) => d.name === ctx.dept) : null;
    if (dept) remaining = dept.budget_remaining;
  } catch { /* static seed balance fallback */ }
  return {
    approvers: (data.proposed_owner_ids?.length ? data.proposed_owner_ids.map((id, i) => id ? nameOf(id) : data.approvers[i]) : data.approvers) || [],
    approverRoles: data.approvers || [],
    notes: [...(data.blocking_reasons || []), ...(data.delegate ? [`Delegate: ${nameOf(data.delegate)} (P-07)`] : [])],
    quotesRequired: data.quotes_required,
    vendorStatus: data.vendor_status === "pending" ? "pending_onboarding" : data.vendor_status,
    budgetRemaining: remaining,
    budgetAfter: Math.max(0, remaining - ctx.amount),
    budgetStatus: data.budget_status,
    expectedWaitHours: Math.round((data.expected_wait_hours_total || 0) * 10) / 10,
    policyTrace: data.trace,
    decision: data.decision,
  };
};
