export type Investigation = {
  id: string; query?: string; status?: string; summary?: string;
  records_examined?: number; created_at?: string; completed_at?: string;
  [key: string]: unknown;
};

export type Finding = {
  id: string; investigation_id?: string; agent_name?: string; category?: string;
  severity?: string; confidence?: number; title?: string; explanation?: string;
  nct_id?: string; source_url?: string; review_status?: string;
  evidence_summary?: Record<string, unknown>; created_at?: string;
  [key: string]: unknown;
};

export type Evidence = {
  id?: string; finding_id?: string; source?: string; evidence_type?: string;
  title?: string; content?: string; details?: unknown; url?: string;
  observed_at?: string; created_at?: string; [key: string]: unknown;
};

export type Review = {
  id?: string; finding_id?: string; decision?: string; status?: string;
  notes?: string; reviewer?: string; created_at?: string; [key: string]: unknown;
};

export type PageData<T> = { items: T[]; total?: number; limit?: number; offset?: number };
