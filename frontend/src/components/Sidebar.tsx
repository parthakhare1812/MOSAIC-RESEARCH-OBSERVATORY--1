import { Activity, Atom, BookOpenCheck, Compass, FileClock, FlaskConical, Orbit, ShieldCheck, Waypoints, X } from "lucide-react";

export type Page = "overview" | "investigations" | "findings" | "reviews" | "memory" | "reports" | "system";
const links: { id: Page; label: string; icon: any; group: string; index: string }[] = [
  { id: "overview", label: "Observatory", icon: Orbit, group: "RESEARCH SPACE", index: "01" },
  { id: "investigations", label: "Expeditions", icon: Compass, group: "RESEARCH SPACE", index: "02" },
  { id: "findings", label: "Signal atlas", icon: Waypoints, group: "RESEARCH SPACE", index: "03" },
  { id: "reviews", label: "Peer review desk", icon: ShieldCheck, group: "RESEARCH SPACE", index: "04" },
  { id: "reports", label: "Field records", icon: FileClock, group: "KNOWLEDGE", index: "05" },
  { id: "memory", label: "Research memory", icon: BookOpenCheck, group: "KNOWLEDGE", index: "06" },
  { id: "system", label: "Infrastructure", icon: Activity, group: "SYSTEM", index: "07" },
];

export default function Sidebar({ page, setPage, open, close }: {
  page: Page; setPage: (p: Page) => void; open: boolean; close: () => void;
}) {
  return <>
    {open && <div className="mobile-scrim" onClick={close} />}
    <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-mark"><Atom size={23} strokeWidth={1.5}/><span/></div>
        <div><div className="brand-name">MOSAIC<span>®</span></div><div className="brand-sub">RESEARCH OBSERVATORY</div></div>
        <button className="icon-btn sidebar-close" onClick={close}><X size={18}/></button>
      </div>
      <div className="workspace-switch"><div className="workspace-dot">M.</div><div className="workspace-copy"><b>Field station / 01</b><span>Private research environment</span></div><span className="station-live"><i/>LIVE</span></div>
      {["RESEARCH SPACE", "KNOWLEDGE", "SYSTEM"].map(group => <div className="nav-group" key={group}>
        <div className="nav-label">{group}</div>
        {links.filter(x => x.group === group).map(item => {
          const Icon = item.icon;
          return <button key={item.id} className={`nav-link ${page === item.id ? "active" : ""}`} onClick={() => { setPage(item.id); close(); }}>
            <span className="nav-index">{item.index}</span><Icon size={16} strokeWidth={1.6}/><span className="nav-name">{item.label}</span>
          </button>;
        })}
      </div>)}
      <div className="sidebar-bottom">
        <div className="observatory-note"><div className="note-rule"/><p>“Evidence is not a conclusion. It is the beginning of a better question.”</p><span>MOSAIC PRINCIPLE / 001</span></div>
        <div className="sidebar-version"><span className="status-dot"/> LOCAL INSTANCE <span>v1.0</span></div>
      </div>
    </aside>
  </>;
}
