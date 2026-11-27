import { AlertCircle, CheckCircle2, LoaderCircle, RefreshCw, Search, X } from "lucide-react";
import type { ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>{children}</section>;
}
export function SectionTitle({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return <div className="section-title"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>;
}
export function Status({ value }: { value?: string }) {
  const s = (value || "unknown").toLowerCase();
  const cls = ["completed", "confirmed", "healthy", "ready", "connected"].includes(s) ? "good" :
    ["pending", "needs_more_evidence", "running", "in_progress"].includes(s) ? "warn" :
    ["rejected", "failed", "unhealthy", "error"].includes(s) ? "bad" : "neutral";
  return <span className={`status-chip ${cls}`}><i/>{(value || "Unknown").replaceAll("_", " ")}</span>;
}
export function Empty({ title, detail }: { title: string; detail: string }) {
  return <div className="empty-state"><div className="empty-icon"><Search size={20}/></div><b>{title}</b><p>{detail}</p></div>;
}
export function Loading({ label = "Loading workspace…" }: { label?: string }) {
  return <div className="loading-state"><LoaderCircle className="spin" size={20}/>{label}</div>;
}
export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return <div className="error-banner"><AlertCircle size={18}/><span>{message}</span>{onRetry && <button onClick={onRetry}><RefreshCw size={14}/> Retry</button>}</div>;
}
export function Toast({ message, kind, close }: { message: string; kind: "success" | "error"; close: () => void }) {
  return <div className={`toast ${kind}`}><span>{kind === "success" ? <CheckCircle2 size={17}/> : <AlertCircle size={17}/>}</span>{message}<button onClick={close}><X size={15}/></button></div>;
}
export function Metric({ label, value, note, icon, tone = "blue" }: { label: string; value: string | number; note?: string; icon: ReactNode; tone?: string }) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}>{icon}</div></div><div className="metric-value">{value}</div>{note && <div className="metric-note">{note}</div>}</div>;
}
export function formatDate(value?: string) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
export function percent(value?: number) {
  if (value === undefined || value === null || Number.isNaN(Number(value))) return "—";
  return `${Math.round(Number(value) * 100)}%`;
}
