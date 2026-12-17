import { useState } from "react";
import { ReactFlow, Background, Controls, Handle, Position, useNodesState } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Play, Webhook, Clock, Globe, Mail, Database, GitBranch, Shuffle, Sparkles } from "lucide-react";
import StepTestPanel from "./StepTestPanel";
import { invalidate, observed, upstream } from "./samples";
import NodeConfigPanel from "./NodeConfigPanel";
import { canConnect, loadGraph, serialize } from "./graph";

const palette = [
  ["trigger", "Manual Trigger", Play, "Run with sample data", { trigger_type: "manual", sample_data: {} }],
  ["trigger", "Webhook Trigger", Webhook, "Receive a POST", { trigger_type: "webhook" }],
  ["trigger", "Schedule Trigger", Clock, "Repeat on a timer", { trigger_type: "schedule", interval_seconds: 3600 }],
  ["http", "HTTP Request", Globe, "Call an API", { method: "GET", url: "" }],
  ["email", "Send Email", Mail, "Send to Mailpit", { to: "", subject: "", body: "" }],
  ["storage", "Save Record", Database, "Store collection data", { collection: "", data: {} }],
  ["condition", "Condition", GitBranch, "Split true and false", { left: "", operator: "equals", right: "" }],
  ["transform", "Transform", Shuffle, "Map output fields", { mapping: {} }],
  ["ai", "AI Action", Sparkles, "Process text", { operation: "summarize", input: "" }],
];

function Card({ data, selected }) {
  const { type, config, name } = data;
  const incomplete = !name.trim() || Object.values(config).some(v => v === "" || (Array.isArray(v) && !v.length))
    || (config.operation === "write" && !config.instructions);
  return <div className={"step-card " + type + (selected ? " chosen" : "")}>
    {type !== "trigger" && <Handle type="target" position={Position.Left} />}
    <small>{config.trigger_type ?? type}</small>
    <strong>{name || "Untitled"}</strong>
    <small>{incomplete ? "Needs input" : "Fields filled"}</small>
    {type === "condition" ? ["true", "false"].map((id, i) =>
      <span key={id} style={{ position: "absolute", right: 0, top: i ? "64%" : "18%", paddingRight: 12 }}>
        {id}<Handle id={id} type="source" position={Position.Right} />
      </span>) : <Handle type="source" position={Position.Right} />}
  </div>;
}
const nodeTypes = { workflow: Card };

export default function WorkflowCanvas({ id, readOnly = false, testing, setTesting, draft, editText, invalid, setInvalid, error }) {
  const [initial] = useState(() => loadGraph(draft));
  const [nodes, setNodes, onNodesChange] = useNodesState(initial.nodes);
  const [edges, setEdges] = useState(initial.edges);
  const [api, setApi] = useState(null);
  const [notice, setNotice] = useState("");
  const node = nodes.find(n => n.selected);
  const edge = edges.find(e => e.selected);

  const [results, setResults] = useState(new Map());
  const sources = node ? upstream(node.id, nodes, edges) : [];
  const samples = Object.fromEntries(sources.map(n => [n.id, observed(n, results)])
    .filter(([, value]) => value));

  function record(result) {
    setResults(old => {
      const next = invalidate(old, edges, [node.id]);
      if (result) next.set(node.id, result);
      return next;
    });
  }

  function commit(next, links = edges) {
    const changed = nodes.filter(n => next.find(item => item.id === n.id)?.data !== n.data).map(n => n.id);
    for (const link of edges) if (!links.some(e => e.id === link.id)) changed.push(link.target);
    for (const link of links) if (!edges.some(e => e.id === link.id)) changed.push(link.target);
    if (changed.length) setResults(old => invalidate(old, [...edges, ...links], changed));
    setNodes(next);
    setEdges(links);
    setNotice("");
    editText(serialize(next, links));
  }

  function add(index, point) {
    const [type, name, , , config] = palette[index];
    if (type === "trigger" && nodes.some(n => n.data.type === type)) return;
    const position = point ?? { x: nodes.length ? Math.max(...nodes.map(n => n.position.x)) + 245 : 20, y: 100 };
    const item = { id: crypto.randomUUID(), type: "workflow", position, data: { type, name, config }, selected: true };
    commit([...nodes.map(n => ({ ...n, selected: false })), item], edges.map(e => ({ ...e, selected: false })));
    if (!point) requestAnimationFrame(() => api.fitView({ maxZoom: 1 }));
  }

  function remove() {
    if (node && !window.confirm("Delete this node and its connections?")) return;
    commit(nodes.filter(n => n !== node), edges.filter(e => node ?
      e.source !== node.id && e.target !== node.id : e !== edge));
  }

  return <div className={readOnly ? "builder snapshot" : "builder"} inert={!!testing}>
    {!readOnly && <div className="palette" inert={!!invalid}>
      {palette.map(([type, name, Icon, hint], index) => <div key={name}>
        {[0, 3].includes(index) && <h3>{index ? "Actions" : "Triggers"}</h3>}
        <button draggable disabled={!api || (type === "trigger" && nodes.some(n => n.data.type === type))}
          onDragStart={e => e.dataTransfer.setData("application/automateflow", String(index))}
          onClick={() => add(index)}>
          <Icon size={15} /> {name}<small>{hint}</small>
        </button>
      </div>)}
    </div>}
    <div className="workspace" inert={!!invalid} onDragOver={e => e.preventDefault()} onDrop={e => {
      e.preventDefault();
      const index = e.dataTransfer.getData("application/automateflow");
      if (!readOnly && /^[0-8]$/.test(index)) add(index, api.screenToFlowPosition({ x: e.clientX, y: e.clientY }));
    }}>
      <ReactFlow nodesDraggable={!readOnly} nodesConnectable={!readOnly} nodes={nodes} edges={edges} nodeTypes={nodeTypes} onInit={setApi}
        fitView fitViewOptions={{ maxZoom: 1 }} deleteKeyCode={null} multiSelectionKeyCode={null}
        onNodesChange={onNodesChange} onEdgesChange={changes => setEdges(old => changes.applyTo(old))}
        onNodeDragStop={(_, moved) => !readOnly && commit(nodes.map(n => n.id === moved.id ? moved : n))}
        onConnect={link => {
          if (!canConnect(nodes, edges, link)) {
            setNotice("Use a free output and a different downstream input. Loops and duplicate connections are blocked.");
            return;
          }
          commit(nodes, [...edges, { ...link, id: crypto.randomUUID(), label: link.sourceHandle }]);
        }}>
        <Controls showInteractive={false} /><Background />
      </ReactFlow>
      {!nodes.length && <div className="empty-tip">Click or drag a trigger here to begin.</div>}
    </div>
    <div className="inspector">
      <h3>Configuration</h3>
      {notice && <p role="alert">{notice}</p>}
      {invalid && <p role="alert">Fix JSON in {invalid} to continue.</p>}
      {node && readOnly ? <><strong>{node.data.name}</strong><pre>{JSON.stringify(node.data.config, null, 2)}</pre></> :
        node ? <NodeConfigPanel sources={sources} results={results} key={node.id} node={node} invalid={invalid} setInvalid={setInvalid}
        update={fields => commit(nodes.map(n => n === node ? { ...n, data: { ...n.data, ...fields } } : n))} />
        : edge ? <p>Connection {edge.sourceHandle}</p> : <p>Select a step to edit it. Drag between dots to connect steps.</p>}
      {!readOnly && (node || edge) && <button disabled={!!invalid} className="danger" onClick={remove}>Delete {node ? "node" : "edge"}</button>}
      {node && !readOnly && !invalid && <StepTestPanel key={JSON.stringify([node.id, node.data.config, sources.map(n => n.id)])}
        id={id} draft={draft} nodeId={node.id} samplesById={samples} cached={results.get(node.id)}
        onBusy={setTesting} onResult={record} />}
      {error && <p role="alert">{error}</p>}
    </div>
  </div>;
}
