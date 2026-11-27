import { useState } from "react";
import { Download, FileJson, FileText, History, Search } from "lucide-react";
import { Card, Empty, SectionTitle, Status, formatDate } from "../components/UI";

function download(name: string, content: string, type: string) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = url; a.download = name; a.click();
  URL.revokeObjectURL(url);
}

export default function Reports({ investigations, audit, onLoadReport, report, busy }: any) {
  const [selected, setSelected] = useState("");
  const [search, setSearch] = useState("");
  const list = investigations.filter((x: any) => `${x.query || ""} ${x.id}`.toLowerCase().includes(search.toLowerCase()));
  const active = selected || list[0]?.id || "";
  const getReport = () => { if (active) { setSelected(active); onLoadReport(active); } };
  return <div className="two-column reports-grid">
    <Card><SectionTitle title="Investigation reports" subtitle="Generate a complete view of evidence and review history."/>
      <div className="filter-search"><Search size={16}/><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Find an investigation"/></div>
      <div className="report-list">{list.map((x: any) => <button key={x.id} className={`report-item ${active === x.id ? "active" : ""}`} onClick={() => setSelected(x.id)}><div className="report-icon"><FileText size={18}/></div><div><b>{x.query || "Investigation"}</b><small>{String(x.id).slice(0, 16)}… · {formatDate(x.created_at)}</small></div></button>)}</div>
      <button className="primary-btn full-btn" disabled={!active || busy} onClick={getReport}> {busy ? "Generating…" : "Generate report"} </button>
      {report && <div className="download-actions"><button className="secondary-btn" onClick={() => download(`mosaic-report-${active}.json`, JSON.stringify(report, null, 2), "application/json")}><FileJson size={15}/> JSON</button><button className="secondary-btn" onClick={() => download(`mosaic-report-${active}.txt`, typeof report === "string" ? report : JSON.stringify(report, null, 2), "text/plain")}><Download size={15}/> Export</button></div>}
    </Card>
    <Card><SectionTitle title="Audit activity" subtitle="Recent traceable actions recorded by the backend"/>
      {audit.length ? <div className="timeline">{audit.slice(0, 30).map((a: any, i: number) => <div className="timeline-item" key={a.id || i}><div className="timeline-dot"/><div><b>{a.action || a.event || "System event"}</b><p>{a.entity_type || "Record"} {a.entity_id ? `· ${String(a.entity_id).slice(0, 12)}` : ""}</p><small>{formatDate(a.created_at)}</small></div></div>)}</div> : <Empty title="No audit events returned" detail="Audit activity will appear here when available from the API."/>}
    </Card>
    {report && <Card className="report-preview"><SectionTitle title="Report response" subtitle="Structured report returned by MOSAIC"/><pre>{JSON.stringify(report, null, 2)}</pre></Card>}
  </div>;
}
