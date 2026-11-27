import { Menu, Radio, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";
import type { Page } from "./Sidebar";

const titles: Record<Page, [string, string, string]> = {
  overview: ["The observatory", "A living map of the evidence landscape.", "OBSERVATION DECK"],
  investigations: ["Research expeditions", "Follow a question through registries, literature and evidence.", "FIELDWORK"],
  findings: ["Signal atlas", "Patterns, gaps and connections surfaced for human examination.", "DISCOVERY"],
  reviews: ["Peer review desk", "A deliberate pause between machine detection and human judgement.", "HUMAN REVIEW"],
  reports: ["Field records", "Traceable research histories, evidence snapshots and audit trails.", "ARCHIVE"],
  memory: ["Research memory", "What the system has observed, learned and retained.", "KNOWLEDGE SYSTEM"],
  system: ["Infrastructure", "The instruments and local systems supporting the observatory.", "INSTRUMENTATION"],
};

export default function Layout({ page, children, onMenu, onRefresh, refreshing }: {
  page: Page; children: ReactNode; onMenu: () => void; onRefresh: () => void; refreshing: boolean;
}) {
  const [title, subtitle, section] = titles[page];
  return <main className="main-shell">
    <header className="topbar">
      <button className="icon-btn mobile-menu" onClick={onMenu}><Menu size={20}/></button>
      <div className="top-breadcrumb"><span>FIELD STATION 01</span><b>/</b><strong>{section}</strong></div>
      <div className="top-actions">
        <div className="api-indicator"><Radio size={12}/><span className="status-dot"/> LOCAL SIGNAL</div>
        <button className="icon-btn refresh-control" title="Refresh observations" onClick={onRefresh}><RefreshCw size={16} className={refreshing ? "spin" : ""}/></button>
        <div className="avatar">PK</div>
      </div>
    </header>
    <div className="page-content">
      <div className="page-heading"><div><div className="eyebrow"><span className="eyebrow-line"/> MOSAIC / {section}</div><h1>{title}</h1><p>{subtitle}</p></div>
        <div className="heading-meta"><span className="live-badge"><i/> SYSTEM OPERATIONAL</span><span className="date-label">{new Date().toLocaleDateString(undefined, { weekday: "long", day: "2-digit", month: "long", year: "numeric" })}</span></div>
      </div>
      {children}
      <footer className="footer"><span><b>MOSAIC®</b> — A LOCAL CLINICAL RESEARCH OBSERVATORY</span><span>Signals invite scrutiny. They do not establish misconduct.</span></footer>
    </div>
  </main>;
}
