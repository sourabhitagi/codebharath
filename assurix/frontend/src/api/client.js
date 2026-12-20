// Single place for network config. All calls live in src/api/ only.
// Tries the real FastAPI backend first; falls back to src/mock/ so the
// UI works before the backend is ready. Flip USE_MOCK to force mock.
export const USE_MOCK = false;
export const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

export async function apiFetch(path, options = {}, mockFn) {
  if (!USE_MOCK) {
    try {
      const res = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        // Backend error format: { error, message, missing_fields }
        throw { error: data.error || "api_error", message: data.message || (typeof data.detail === "string" ? data.detail : "Request failed."), missing_fields: data.missing_fields || data.detail?.fields?.flatMap((f) => f.field || []) || [] };
      }
      return data;
    } catch (e) {
      if (e && e.error && e.error !== "api_error") throw e;
      if (!mockFn || options.method === "POST" && path !== "/sandbox/evaluate") throw { error: "unreachable", message: "Backend unreachable.", missing_fields: [] };
      // fall through to mock
    }
  }
  await new Promise((r) => setTimeout(r, 350)); // visible loading state
  return mockFn();
}
export const post = (body) => ({ method: "POST", body: JSON.stringify(body || {}) });
