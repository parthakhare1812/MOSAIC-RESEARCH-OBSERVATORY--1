import { useMemo, useState } from "react";
import { ExternalLink, Search, SlidersHorizontal } from "lucide-react";
import { Card, Empty, SectionTitle, Status, formatDate, percent } from "../components/UI";
import type { Finding } from "../types";

export default function Findings({ findings, onSelect }: { findings: Finding[]; onSelect: (f: Finding) => void }) {
  const [search, setSearch] = useState("");
  const [review, setReview] = useState("all");
  const [severity, setSeverity] = useState("all");
  const filtered = useMemo(() => findings.filter(f => {
    const text = `${f.title || ""} ${f.nct_id || ""} ${f.agent_name || ""} ${f.category || ""}`.toLowerCase();
    return text.includes(search.toLowerCase()) && (review === "all" || (f.review_status || "pending") === review) && (severity === "all" || (f.severity || "").toLowerCase() === severity);
  }), [findings, search, review, severity]);
  return <Card>
    <SectionTitle title="All research signals" subtitle="Signals remain reviewable and evidence-dependent; confidence is not a misconduct probability."/>
    <div className="toolbar"><div className="filter-search wide"><Search size={16}/><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search title, trial ID, agent…"/></div><div className="select-filter"><SlidersHorizontal size={15}/><select value={review} onChange={e => setReview(e.target.value)}><option value="all">All review states</option><option value="pending">Pending</option><option value="confirmed">Confirmed</option><option value="rejected">Rejected</option><option value="needs_more_evidence">Needs more evidence</option></select></div><select className="plain-select" value={severity} onChange={e => setSeverity(e.target.value)}><option value="all">All severities</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></div>
    {filtered.length ? <div className="table-wrap"><table className="data-table"><thead><tr><th>RESEARCH SIGNAL</th><th>AGENT</th><th>SEVERITY</th><th>CONFIDENCE</th><th>REVIEW</th><th>CREATED</th><th/></tr></thead><tbody>{filtered.map(f => <tr key={f.id} className="click-row" onClick={() => onSelect(f)}><td><b>{f.title || "Untitled signal"}</b><small className="sub-cell">{f.nct_id || f.category || String(f.id).slice(0, 8)}</small></td><td>{f.agent_name || "—"}</td><td><span className={`severity-text ${(f.severity || "medium").toLowerCase()}`}>{f.severity || "—"}</span></td><td><div className="confidence-cell"><div className="confidence-track"><i style={{width: `${Math.max(0, Math.min(100, Number(f.confidence || 0) * 100))}%`}}/></div>{percent(f.confidence)}</div></td><td><Status value={f.review_status}/></td><td>{formatDate(f.created_at)}</td><td><span className="table-arrow">↗</span></td></tr>)}</tbody></table></div> : <Empty title="No signals match these filters" detail="Adjust your search or clear one of the filters."/>}
    <div className="table-foot">Showing {filtered.length} of {findings.length} signal(s)</div>
  </Card>;
}
