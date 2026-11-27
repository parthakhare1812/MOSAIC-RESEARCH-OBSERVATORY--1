import { Database, HeartPulse, Server, ShieldCheck } from "lucide-react";
import { Card, Empty, Metric, SectionTitle, Status } from "../components/UI";

export default function System({ health, ready, database, counts, memory }: any) {
  const tables = database?.tables || [];
  return <>
    <div className="metrics-grid three">
      <Metric label="API service" value={health?.status || "Unknown"} note="GET /health" icon={<Server size={18}/>} tone="blue"/>
      <Metric label="Readiness" value={ready?.status || "Unknown"} note="GET /ready" icon={<HeartPulse size={18}/>} tone="teal"/>
      <Metric label="Database" value={database?.connected ? "Connected" : "Unknown"} note="Local PostgreSQL" icon={<Database size={18}/>} tone="violet"/>
    </div>
    <div className="two-column">
      <Card><SectionTitle title="Service diagnostics" subtitle="Live status from the local API"/><div className="diagnostic-list">{[["API health", health?.status],["Application readiness",ready?.status],["Database connection",database?.connected ? "connected" : "unknown"],["Environment",health?.environment || "—"]].map(([k,v])=><div className="diagnostic-row" key={k}><span>{k}</span><Status value={String(v || "unknown")}/></div>)}</div></Card>
      <Card><SectionTitle title="Stored reference data" subtitle="Counts returned by the backend"/><div className="diagnostic-list">{Object.entries(counts || {}).map(([k,v])=><div className="diagnostic-row" key={k}><span>{k.replaceAll("_"," ")}</span><b>{String(v)}</b></div>)}</div></Card>
    </div>
    <Card><SectionTitle title="Database schema" subtitle={`${tables.length} table(s) detected`}/>{tables.length ? <div className="table-chips">{tables.map((t: string)=><span key={t}><Database size={14}/>{t}</span>)}</div> : <Empty title="No table metadata" detail="The database status endpoint did not return a table list."/>}</Card>
    <div className="disclaimer"><ShieldCheck size={17}/><span>MOSAIC runs as a local application. Keep the API bound to localhost unless you intentionally configure a trusted network environment.</span></div>
  </>;
}
