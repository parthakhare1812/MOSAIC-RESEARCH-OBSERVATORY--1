import type { Evidence, Finding, Investigation, PageData, Review } from "../types";

const BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  const raw = await response.text();
  let data: any = null;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  if (!response.ok) {
    const detail = typeof data === "object" && data ? (data.detail || data.message) : data;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return data as T;
}

const query = (params: Record<string, string | number | undefined>) => {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== "") search.set(k, String(v)); });
  const s = search.toString();
  return s ? `?${s}` : "";
};

export const api = {
  base: BASE,
  health: () => request<any>("/health"),
  ready: () => request<any>("/ready"),
  database: () => request<any>("/database/status"),
  investigations: (limit = 50, offset = 0) => request<PageData<Investigation>>(`/investigations${query({limit, offset})}`),
  investigation: (id: string) => request<any>(`/investigations/${id}`),
  createInvestigation: (payload: { query: string; limit: number }) =>
    request<any>("/investigations", { method: "POST", body: JSON.stringify(payload) }),
  findings: (limit = 100, offset = 0, status?: string) =>
    request<PageData<Finding>>(`/findings${query({limit, offset, status})}`),
  finding: (id: string) => request<any>(`/findings/${id}`),
  evidence: (id: string) => request<any>(`/findings/${id}/evidence`),
  reviews: (id: string) => request<any>(`/findings/${id}/reviews`),
  submitReview: (id: string, payload: { decision: string; notes: string; reviewer: string }) =>
    request<any>(`/findings/${id}/review`, { method: "POST", body: JSON.stringify(payload) }),
  verify: (id: string) => request<any>(`/investigations/${id}/verify`, { method: "POST", body: "{}" }),
  reconcile: (id: string) => request<any>(`/investigations/${id}/reconcile`, { method: "POST", body: "{}" }),
  reassess: (id: string) => request<any>(`/investigations/${id}/reassess`, { method: "POST", body: "{}" }),
  report: (id: string) => request<any>(`/investigations/${id}/report`),
  memory: () => request<any>("/memory"),
  audit: (limit = 100) => request<any>(`/audit-logs${query({limit})}`),
  counts: () => request<any>("/reference-data/counts"),
};

export function asArray<T>(value: any): T[] {
  if (Array.isArray(value)) return value;
  if (Array.isArray(value?.items)) return value.items;
  if (Array.isArray(value?.results)) return value.results;
  if (Array.isArray(value?.findings)) return value.findings;
  if (Array.isArray(value?.evidence)) return value.evidence;
  if (Array.isArray(value?.reviews)) return value.reviews;
  if (Array.isArray(value?.logs)) return value.logs;
  return [];
}

export function unwrap<T>(value: any, key: string): T | undefined {
  return value?.[key] ?? value?.data?.[key] ?? value?.data;
}

export type { Evidence, Finding, Investigation, Review };
