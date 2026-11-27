import { useState } from "react";
import { ArrowRight, Play, Search, ShieldCheck, RefreshCw, GitMerge, Gauge } from "lucide-react";
import { Card, Empty, ErrorBanner, SectionTitle, Status, formatDate } from "../components/UI";
import type { Investigation } from "../types";

export default function Investigations({ items, selected, setSelected, onCreate, onAction, busy, error }: any) {
  const [term, setTerm] = useState("");
  const [limit, setLimit] = useState(100);
  const [query, setQuery] = useState("");
  const filtered = items.filter((x: Investigation) => `${x.query || ""} ${x.id}`.toLowerCase().includes(term.toLowerCase()));
  const current = selected || items[0];
  return <>
    <Card>
      <SectionTitle title="Start an investigation" subtitle="Search the local corpus of ClinicalTrials.gov and PubMed records."/>
      <form className="investigation-form" onSubmit={e => { e.preventDefault(); if (query.trim()) onCreate(query.trim(), limit); }}>
        <label className="field grow"><span>Research topic or query</span><div className="input-icon"><Search size={17}/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="e.g. diabetes, oncology, cardiovascular outcomes" required/></div></label>
        <label className="field limit-field"><span>Record limit</span><select value={limit} onChange={e => setLimit(Number(e.target.value))}><option value={25}>25 records</option><option value={50}>50 records</option><option value={100}>100 records</option><option value={250}>250 records</option><option value={500}>500 records</option></select></label>
        <button className="primary-btn submit-investigation" disabled={busy || !query.trim()}><Play size={15} fill="currentColor"/>{busy ? "Running…" : "Run investigation"}</button>
      </form>
      <div className="form-hint"><ShieldCheck size={14}/> Investigations use locally stored records. New source ingestion remains a separate workflow.</div>
      {error && <ErrorBanner message={error}/>}
    </Card>
    <div className="two-column">
      <Card>
        <SectionTitle title="Investigation history" subtitle={`${items.length} saved investigation(s)`}/>
        <div className="filter-search"><Search size={16}/><input value={term} onChange={e => setTerm(e.target.value)} placeholder="Filter by query or ID"/></div>
        {filtered.length ? <div className="investigation-list">{filtered.map((x: Investigation) => <button key={x.id} className={`investigation-item ${current?.id === x.id ? "selected" : ""}`} onClick={() => setSelected(x)}><div className="investigation-icon"><Search size={17}/></div><div className="investigation-copy"><b>{x.query || "Investigation"}</b><small>{String(x.id).slice(0, 13)}… · {formatDate(x.created_at)}</small><span>{x.summary || `${x.records_examined ?? 0} records examined`}</span></div><Status value={x.status}/><ArrowRight size={15}/></button>)}</div> : <Empty title="No matching investigations" detail="Try a different search or start a new investigation."/>}
      </Card>
      <Card>
        <SectionTitle title="Investigation workspace" subtitle="Evidence workflow actions"/>
        {current ? <>
          <div className="selected-query"><span>SELECTED INVESTIGATION</span><h3>{current.query || "Investigation"}</h3><code>{current.id}</code><Status value={current.status}/><p>{current.summary || "No summary available."}</p></div>
          <div className="workflow-actions">
            <button className="workflow-btn" disabled={busy} onClick={() => onAction("verify", current.id)}><ShieldCheck size={17}/><span><b>Verify evidence</b><small>Refresh registry and PubMed checks</small></span><ArrowRight size={15}/></button>
            <button className="workflow-btn" disabled={busy} onClick={() => onAction("reconcile", current.id)}><GitMerge size={17}/><span><b>Reconcile publications</b><small>Classify explicit and potential links</small></span><ArrowRight size={15}/></button>
            <button className="workflow-btn" disabled={busy} onClick={() => onAction("reassess", current.id)}><Gauge size={17}/><span><b>Reassess findings</b><small>Recalculate evidence-quality scores</small></span><ArrowRight size={15}/></button>
          </div>
          <div className="workflow-note"><RefreshCw size={14}/> These actions write verification, reconciliation or reassessment history to your local database.</div>
        </> : <Empty title="Select an investigation" detail="Choose a saved investigation to view its workflow and actions."/>}
      </Card>
    </div>
  </>;
}
