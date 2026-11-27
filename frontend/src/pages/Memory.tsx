import { Brain, Layers3, Network, Workflow } from "lucide-react";
import { Card, Empty, Metric, SectionTitle } from "../components/UI";

export default function Memory({ memory }: { memory: any }) {
  const layers = ["episodic", "procedural", "semantic"];
  const values = layers.map(name => ({ name, data: memory?.[name] ?? memory?.layers?.[name] ?? null }));
  const count = (x: any) => Array.isArray(x) ? x.length : Number(x?.count ?? x?.total ?? (x ? 1 : 0));
  return <>
    <div className="metrics-grid three">
      <Metric label="Episodic memory" value={count(values[0].data)} note="Investigation experiences" icon={<Layers3 size={18}/>} tone="blue"/>
      <Metric label="Procedural memory" value={count(values[1].data)} note="Review feedback and learned process" icon={<Workflow size={18}/>} tone="violet"/>
      <Metric label="Semantic memory" value={count(values[2].data)} note="Conceptual knowledge entries" icon={<Network size={18}/>} tone="teal"/>
    </div>
    <Card><SectionTitle title="Three-layer memory architecture" subtitle="Inspect what MOSAIC has retained across its memory layers."/>
      <div className="memory-grid">{values.map((v, i) => <div className="memory-card" key={v.name}><div className={`memory-icon memory-${i}`}><Brain size={19}/></div><h3>{v.name.charAt(0).toUpperCase()+v.name.slice(1)}</h3><p>{["Records investigation context and outcomes over time.","Captures human review feedback and procedural guidance.","Stores reusable concepts and relationships for retrieval."][i]}</p><div className="memory-data">{v.data == null ? <Empty title="No data returned" detail="The API did not return entries for this layer."/> : <pre>{JSON.stringify(v.data, null, 2)}</pre>}</div></div>)}</div>
    </Card>
  </>;
}
