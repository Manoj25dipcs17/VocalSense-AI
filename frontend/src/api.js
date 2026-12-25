const BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.status = status;
  }
}

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(BASE + path, options);
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw new ApiError(`Cannot reach the backend at ${BASE}. Start it with "uvicorn app.main:app --port 8000".`);
  }
  let body = null;
  try {
    body = await res.json();
  } catch {
    /* non-JSON response */
  }
  if (!res.ok) {
    let detail = body && body.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join("; ");
    throw new ApiError(detail || `Request failed (${res.status})`, res.status);
  }
  return body;
}

export const api = {
  base: BASE,
  health: () => request("/api/health"),
  stats: () => request("/api/stats"),
  history: ({ search = "", emotion = "", limit = 100 } = {}) => {
    const q = new URLSearchParams({ limit: String(limit) });
    if (search) q.set("search", search);
    if (emotion) q.set("emotion", emotion);
    return request(`/api/history?${q}`);
  },
  historyItem: (id) => request(`/api/history/${id}`),
  clearHistory: () => request("/api/history", { method: "DELETE" }),
  predictUpload: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/predict/upload", { method: "POST", body: form });
  },
  predictLive: (blob, sessionId, signal) => {
    const form = new FormData();
    form.append("file", blob, "window.wav");
    form.append("session_id", sessionId);
    return request("/api/predict/live", { method: "POST", body: form, signal });
  },
};
