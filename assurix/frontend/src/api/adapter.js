// Integration adapter: translates Kiran's FastAPI contract into the shapes
// Shrihari's screens already render. No policy logic lives here — every
// decision, owner and status below comes from the backend response.
export const USER_NAMES = {
  E01: "Rohan Desai", E02: "Ms Fernandes", E03: "Arjun Rao", E04: "Meera Shah",
  E05: "Vikram Sen", E06: "Aditi Kulkarni", E07: "Neha Iyer", E08: "Kavya Menon",
  E09: "Ishaan Patel", E10: "Prakash Nair", E11: "Divya Rao", E12: "Aman Joseph",
  E13: "Anita Das", E14: "Sanjay Verma", E15: "Pooja Bhat", E16: "Farah Khan",
  E17: "Rahul Sethi", E18: "Nisha Roy",
};
export const USER_IDS = Object.fromEntries(Object.entries(USER_NAMES).map(([id, name]) => [name, id]));
export const nameOf = (id) => USER_NAMES[id] || id || "Workflow engine";

const STEP_STATUS = {
  READY: "ready", IN_PROGRESS: "ready", WAITING_APPROVAL: "waiting",
  ESCALATED: "waiting", COMPLETED: "completed", PENDING: "pending",
  BLOCKED: "blocked", REJECTED: "rejected",
};
const STEP_DESC = {
  vendor_onboarding: "Procurement verifies the pending vendor's documents before any approval.",
  quote_collection: "Procurement collects the written quotes P-02 requires.",
  budget_check: "Finance verifies the department budget balance (P-04).",
  security_review: "IT Security reviews sensitive software before approval (P-03).",
  budget_exception_approval: "Finance Head decides the budget exception (P-04).",
  po_execution: "Backend executes notify, email and PO through the mock tools (P-09).",
  delivery_confirmation: "The requester confirms delivery to close the workflow.",
  close: "Workflow closes with the full audit history sealed (P-10).",
};
export function normalizeStep(s) {
  const isApproval = s.kind === "approval" || /^approval_/.test(s.key || "");
  return {
    key: `${s.key}:${s.id}`,
    backendKey: s.key,
    id: s.id,
    title: s.name || s.key,
    owner: s.owner_user_id ? nameOf(s.owner_user_id) : "Workflow engine",
    ownerRole: s.owner_role,
    status: STEP_STATUS[s.status] || "pending",
    desc: STEP_DESC[s.key] || (isApproval ? `Named human approval (${s.owner_role || "approver"}). Sequential — P-01.` : "Workflow step."),
    policies: s.policy_code ? [s.policy_code] : [],
    action: s.owner_user_id ? (isApproval ? "approve" : "complete") : null,
  };
}
const humanize = (v) => String(v || "").replaceAll("_", " ");
export function normalizeDetail(detail) {
  if (!detail || typeof detail !== "object") return detail;
  if (!detail.request) return detail; // already UI-shaped (mock fallback)
  const r = detail.request;
  const planStart = r.confirmed_json?.plan_start_id || 0;
  const steps = (detail.steps || [])
    .filter((s) => s.status !== "SUPERSEDED" && s.id >= planStart)
    .map(normalizeStep);
  const policy = detail.policy || r.policy_result_json || {};
  return {
    id: detail.request_id || r.id,
    status: detail.status || r.status,
    decision: detail.decision,
    ctx: {
      item: r.item || r.subject || "Request",
      amount: r.amount ?? r.confirmed_json?.estimated_cost ?? 0,
      requester: nameOf(r.requester_id),
      dept: r.department || "",
      vendor: r.vendor_name || r.confirmed_json?.vendor || "",
    },
    steps,
    policyTrace: (policy.trace || []).map((t) => ({
      pid: t.code,
      name: humanize(t.effect),
      why: t.detail,
      state: t.passed ? "pass" : (policy.decision === "blocked" ? "block" : "gate"),
    })),
    traps: (detail.trap_alerts || []).map((t) => ({
      type: humanize(t.trap_type),
      pid: t.policy_code,
      severity: t.severity || "high",
      evidence: typeof t.evidence === "string" ? t.evidence : JSON.stringify(t.evidence || {}),
      detail: t.explanation || humanize(t.action),
    })),
    notes: [...(policy.blocking_reasons || []), ...(detail.message ? [detail.message] : [])],
    audit: (detail.audit || []).map((a) => ({
      actor: nameOf(a.actor),
      action: `${humanize(a.action)}${a.detail?.reason ? ` — ${a.detail.reason}` : ""}`,
      policy: a.policy_code || "P-10",
      reason: a.detail?.decision ? humanize(a.detail.decision) : undefined,
      at: a.created_at,
    })),
    toolCalls: (detail.tool_calls || []).map((t) => ({
      tool: `POST /${t.tool}`,
      result: `${t.status}${t.result?.po_id ? ` · ${t.result.po_id}` : ""}${t.result?.message_id ? ` · ${t.result.message_id}` : ""} · approved_by ${(t.payload_summary?.approved_by || []).map(nameOf).join(", ")}`,
    })),
    raw: detail,
  };
}
export function normalizeParse(data, preset) {
  const missing = data.missing_fields || [];
  return {
    ...data,
    intent: data.intent === "purchase" && missing.length ? "missing_info" : data.intent,
    item: data.item || preset?.item || "",
    estimated_cost: data.estimated_cost ?? "",
    vendor: data.vendor || preset?.vendor || "",
    quotes_mentioned: data.quotes_mentioned ?? 0,
    requester: data.requester?.name || preset?.requester || "",
    department: data.requester?.department || preset?.dept || "",
    date: data.request_date || preset?.date || "",
    id: data.source_id || preset?.id,
  };
}
