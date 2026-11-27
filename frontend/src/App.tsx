import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, Atom, CheckCircle2 } from "lucide-react";
import Sidebar, { type Page } from "./components/Sidebar";
import Layout from "./components/Layout";
import { ErrorBanner, Loading, Toast } from "./components/UI";
import { api, asArray } from "./lib/api";
import type { Finding, Investigation } from "./types";
import Overview from "./pages/Overview";
import Investigations from "./pages/Investigations";
import Findings from "./pages/Findings";
import Reviews from "./pages/Reviews";
import Reports from "./pages/Reports";
import Memory from "./pages/Memory";
import System from "./pages/System";

export default function App() {
  const [page, setPage] = useState<Page>("overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [fatal, setFatal] = useState("");
  const [toast, setToast] = useState<{message:string;kind:"success"|"error"}|null>(null);
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [counts, setCounts] = useState<any>({});
  const [health, setHealth] = useState<any>({});
  const [ready, setReady] = useState<any>({});
  const [database, setDatabase] = useState<any>({});
  const [memory, setMemory] = useState<any>({});
  const [audit, setAudit] = useState<any[]>([]);
  const [selectedInvestigation, setSelectedInvestigation] = useState<Investigation|null>(null);
  const [report, setReport] = useState<any>(null);

  const load = useCallback(async (quiet = false) => {
    if (quiet) setRefreshing(true); else setLoading(true);
    setFatal("");
    try {
      const results = await Promise.allSettled([
        api.investigations(100,0), api.findings(200,0), api.counts(),
        api.health(), api.ready(), api.database(), api.memory(), api.audit(100),
      ]);
      const [inv, fin, cnt, h, r, db, mem, aud] = results;
      const failed = results.filter(x => x.status === "rejected");
      if (inv.status === "fulfilled") setInvestigations(asArray<Investigation>(inv.value));
      if (fin.status === "fulfilled") setFindings(asArray<Finding>(fin.value));
      if (cnt.status === "fulfilled") setCounts(cnt.value);
      if (h.status === "fulfilled") setHealth(h.value);
      if (r.status === "fulfilled") setReady(r.value);
      if (db.status === "fulfilled") setDatabase(db.value);
      if (mem.status === "fulfilled") setMemory(mem.value);
      if (aud.status === "fulfilled") setAudit(asArray(aud.value));
      if (failed.length === results.length) throw new Error("The MOSAIC API could not be reached. Start the FastAPI server and check the API URL.");
      if (failed.length) setFatal(`${failed.length} data source(s) could not be loaded. Available workspace data is still shown; check the System Health page.`);
    } catch (e: any) { setFatal(e.message || "Unable to load MOSAIC data."); }
    finally { setLoading(false); setRefreshing(false); }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const refreshAfterWrite = async (message: string) => {
    await load(true);
    setToast({message, kind:"success"});
  };

  const createInvestigation = async (query: string, limit: number) => {
    setBusy(true);
    try {
      const result = await api.createInvestigation({query, limit});
      await load(true);
      const id = result?.investigation?.id || result?.id || result?.investigation_id;
      if (id) {
        const found = (await api.investigations(100,0));
        const item = asArray<Investigation>(found).find(x => x.id === id);
        if (item) setSelectedInvestigation(item);
      }
      setToast({message:"Investigation request completed.",kind:"success"});
    } catch(e:any) { setToast({message:e.message || "Investigation failed.",kind:"error"}); }
    finally { setBusy(false); }
  };

  const investigationAction = async (action: "verify"|"reconcile"|"reassess", id: string) => {
    setBusy(true);
    try {
      const result = action === "verify" ? await api.verify(id) : action === "reconcile" ? await api.reconcile(id) : await api.reassess(id);
      await load(true);
      setToast({message:`${action[0].toUpperCase()+action.slice(1)} completed.`,kind:"success"});
    } catch(e:any) { setToast({message:e.message || `${action} failed.`,kind:"error"}); }
    finally { setBusy(false); }
  };

  const submitReview = async (id: string, decision: string, notes: string) => {
    setBusy(true);
    try {
      await api.submitReview(id, {decision, notes, reviewer:"local_user"});
      await load(true);
      setToast({message:"Review decision saved to MOSAIC.",kind:"success"});
    } catch(e:any) { setToast({message:e.message || "Could not save review.",kind:"error"}); }
    finally { setBusy(false); }
  };

  const loadReport = async (id: string) => {
    setBusy(true);
    try { setReport(await api.report(id)); setToast({message:"Report generated.",kind:"success"}); }
    catch(e:any) { setToast({message:e.message || "Report generation failed.",kind:"error"}); }
    finally { setBusy(false); }
  };

  const navigate = (p: Page, id?: string) => {
    setPage(p);
    if (id) {
      const found = investigations.find(x => x.id === id);
      if (found) setSelectedInvestigation(found);
    }
  };

  if (loading) return <div className="boot-screen"><div className="boot-logo"><Atom size={28}/></div><h1>MOSAIC</h1><p>Connecting your local research workspace…</p><div className="boot-progress"/></div>;

  return <div className="app-shell">
    <Sidebar page={page} setPage={setPage} open={sidebarOpen} close={() => setSidebarOpen(false)}/>
    <Layout page={page} onMenu={() => setSidebarOpen(true)} onRefresh={() => load(true)} refreshing={refreshing}>
      {fatal && <div className="global-warning"><AlertTriangle size={16}/>{fatal}</div>}
      {page === "overview" && <Overview investigations={investigations} findings={findings} counts={counts} health={health} onNavigate={navigate}/>}
      {page === "investigations" && <Investigations items={investigations} selected={selectedInvestigation} setSelected={setSelectedInvestigation} onCreate={createInvestigation} onAction={investigationAction} busy={busy} />}
      {page === "findings" && <Findings findings={findings} onSelect={(f) => { navigate("reviews"); }} />}
      {page === "reviews" && <Reviews findings={findings} onReview={submitReview} busy={busy}/>}
      {page === "reports" && <Reports investigations={investigations} audit={audit} onLoadReport={loadReport} report={report} busy={busy}/>}
      {page === "memory" && <Memory memory={memory}/>}
      {page === "system" && <System health={health} ready={ready} database={database} counts={counts} memory={memory}/>}
    </Layout>
    {toast && <Toast message={toast.message} kind={toast.kind} close={() => setToast(null)}/>}
  </div>;
}
