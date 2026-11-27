import { ArrowUpRight, BookOpen, Fingerprint, FlaskConical, Orbit, ScanSearch, ShieldCheck, Sparkles } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { Card, Empty, Metric, SectionTitle, Status, formatDate, percent } from "../components/UI";
import type { Finding, Investigation } from "../types";

function Constellation({ findings }: { findings: Finding[] }) {
  const nodes = [
    {x:50,y:14,r:5,label:"REGISTRY",tone:"node-cyan"},
    {x:18,y:46,r:4,label:"TRIAL",tone:"node-lime"},
    {x:78,y:43,r:5,label:"PUBLICATION",tone:"node-blue"},
    {x:38,y:78,r:4,label:"SIGNAL",tone:"node-orange"},
    {x:85,y:83,r:3,label:"REVIEW",tone:"node-lime"},
    {x:56,y:48,r:7,label:"MOSAIC",tone:"node-core"},
  ];
  return <div className="constellation">
    <div className="constellation-grid"/>
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      <path d="M50 14 L18 46 L56 48 L78 43 L85 83 L38 78 L56 48 L50 14" />
      <path d="M18 46 L78 43 M38 78 L85 83" className="orbit-line"/>
      <circle cx="56" cy="48" r="26" className="orbit-ring"/>
      <circle cx="56" cy="48" r="38" className="orbit-ring outer"/>
    </svg>
    {nodes.map((n,i)=><div key={i} className={`constellation-node ${n.tone}`} style={{left:`${n.x}%`,top:`${n.y}%`}}><i/><span>{n.label}</span></div>)}
    <div className="constellation-caption"><span>RELATIONSHIP MODEL / LIVE VIEW</span><b>{findings.length.toString().padStart(2,"0")} signals mapped</b></div>
  </div>;
}

export default function Overview({ investigations, findings, counts, health, onNavigate }: any) {
  const pending = findings.filter((f: Finding) => (f.review_status || "pending") === "pending").length;
  const reviewed = findings.length - pending;
  const data = [{name:"Awaiting review",value:pending,color:"#d8a65d"},{name:"Reviewed",value:reviewed,color:"#a8c66c"}].filter(x=>x.value>0);
  const latest = [...investigations].slice(0,4);
  const signals = [...findings].slice(0,4);
  return <>
    <div className="manifesto">
      <div className="manifesto-index">FIELD NOTE <b>001</b><span>·</span> RESEARCH INTEGRITY</div>
      <div className="manifesto-body"><div><div className="manifesto-kicker"><Sparkles size={13}/> THE QUESTION IS THE INSTRUMENT</div><h2>Look closer.<br/><em>Connect what matters.</em></h2><p>MOSAIC observes the space between clinical trial registries and the published record—surfacing the connections, absences and questions that deserve a closer look.</p></div><Constellation findings={findings}/></div>
      <div className="manifesto-bottom"><span>CLINICALTRIALS.GOV <i/> PUBMED <i/> HUMAN REVIEW</span><span>LOCAL RESEARCH ENVIRONMENT / 01</span></div>
    </div>
    <div className="metrics-grid">
      <Metric label="Expeditions conducted" value={investigations.length} note="Saved investigations" icon={<FlaskConical size={17}/>} tone="blue"/>
      <Metric label="Signals in the atlas" value={findings.length} note="Agent-generated research signals" icon={<ScanSearch size={17}/>} tone="violet"/>
      <Metric label="Awaiting examination" value={pending} note="Human review required" icon={<Fingerprint size={17}/>} tone="amber"/>
      <Metric label="Literature indexed" value={counts?.publications ?? "—"} note="PubMed records in local store" icon={<BookOpen size={17}/>} tone="teal"/>
    </div>
    <div className="dashboard-grid">
      <Card className="field-panel">
        <SectionTitle title="Recent expeditions" subtitle="Questions already explored" action={<button className="text-button" onClick={()=>onNavigate("investigations")}>OPEN FIELD LOG <ArrowUpRight size={13}/></button>}/>
        {latest.length ? <div className="expedition-list">{latest.map((x: Investigation,i)=><div className="expedition-row" key={x.id} onClick={()=>onNavigate("investigations",x.id)}><span className="expedition-no">{String(i+1).padStart(2,"0")}</span><div className="expedition-main"><b>{x.query || "Untitled expedition"}</b><small>{String(x.id).slice(0,8)} · {formatDate(x.created_at)}</small><p>{x.summary || `${x.records_examined ?? 0} records examined`}</p></div><Status value={x.status}/><ArrowUpRight size={14}/></div>)}</div>:<Empty title="The field log is empty" detail="Begin an expedition to explore the evidence landscape."/>}
      </Card>
      <Card className="review-summary">
        <SectionTitle title="Review distribution" subtitle="Machine observation / human judgement"/>
        {findings.length ? <><div className="donut-wrap"><ResponsiveContainer width="100%" height={175}><PieChart><Pie data={data} dataKey="value" innerRadius={56} outerRadius={76} paddingAngle={4} stroke="none">{data.map((d,i)=><Cell key={i} fill={d.color}/>)}</Pie><Tooltip/></PieChart></ResponsiveContainer><div className="donut-center"><b>{findings.length}</b><span>OBSERVATIONS</span></div></div><div className="legend-row"><span><i className="legend-dot amber"/> Awaiting <b>{pending}</b></span><span><i className="legend-dot teal"/> Examined <b>{reviewed}</b></span></div><button className="secondary-btn full-btn" onClick={()=>onNavigate("reviews")}>ENTER REVIEW DESK <ArrowUpRight size={13}/></button></>:<Empty title="No observations yet" detail="Review distribution appears after the first investigation."/>}
      </Card>
    </div>
    <Card className="signal-panel">
      <SectionTitle title="Signals emerging" subtitle="Recent observations requiring interpretation" action={<button className="text-button" onClick={()=>onNavigate("findings")}>EXPLORE ATLAS <ArrowUpRight size={13}/></button>}/>
      {signals.length ? <div className="signal-list">{signals.map((f: Finding,i:number)=><div className="signal-row" key={f.id}><span className="signal-sequence">{String(i+1).padStart(2,"0")}</span><div className={`signal-mark ${(f.severity||"medium").toLowerCase()}`}/><div className="signal-main"><b>{f.title||"Research signal"}</b><p>{f.agent_name||f.category||"MOSAIC agent"} {f.nct_id?`· ${f.nct_id}`:""}</p></div><div className="signal-confidence">{percent(f.confidence)}<small>MODEL CONFIDENCE</small></div><Status value={f.review_status}/></div>)}</div>:<Empty title="No signals mapped" detail="Run an investigation to begin populating the signal atlas."/>}
    </Card>
    <div className="research-caveat"><ShieldCheck size={17}/><span><b>THE MOSAIC PRINCIPLE</b> — A signal is a prompt for investigation, never a verdict. Evidence quality, source limitations and human judgement remain central to every interpretation.</span></div>
  </>;
}
