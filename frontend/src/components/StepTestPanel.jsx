import { useState } from "react";
import { testStep } from "../services/executionService";

const warnings = {
  http: "Make a real HTTP request. This may change external data.",
  email: "Send a real message to local Mailpit.",
  ai: "Contact Gemini. This may incur an API charge.",
};

export default function StepTestPanel({ id, draft, nodeId, samplesById, cached, onResult, onBusy }) {
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState("");
  const [samples, setSamples] = useState(() => JSON.stringify(samplesById ?? {}, null, 2));
  const [input, setInput] = useState("");
  const [local, setLocal] = useState(null);
  const result = nodeId ? cached : local;
  const setResult = onResult ?? setLocal;
  const [busy, setBusy] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  let definition;
  try { definition = JSON.parse(draft); } catch { definition = null; }
  const nodes = Array.isArray(definition?.nodes) ? definition.nodes.filter(n =>
    typeof n?.id === "string" && typeof n.name === "string" && typeof n.type === "string") : [];
  const node = nodes.find(n => n.id === (nodeId ?? selected));
  const warning = node && warnings[node.type];

  async function submit() {
    if (busy) return;
    setBusy(true);
    onBusy?.(true);
    setResult(null);
    try {
      const payload = {
        nodes, edges: definition.edges, node_id: node.id,
        sample_outputs: JSON.parse(samples), confirm: confirmed,
      };
      if (input.trim()) payload.input_data = JSON.parse(input);
      setResult((await testStep(id, payload)).data);
    } catch (err) {
      const data = err.response?.data;
      setResult(data?.status ? data : { status: "failed", error: err instanceof SyntaxError
        ? "Enter valid JSON samples." : data?.detail || "Test failed. Check your connection." });
    } finally {
      setConfirmed(false);
      onBusy?.(false);
      setBusy(false);
    }
  }

  if (!open && !nodeId) return <button onClick={() => setOpen(true)}>Test Step</button>;
  return <fieldset className="dashboard-panel trigger-panel" disabled={busy}>
    <h3>{nodeId ? "Test this node" : "Test Step"}</h3>
    <p>Test one node from this draft using sample data. Storage only previews a record.</p>
    {!nodes.length && <p role="alert">Enter a definition with named nodes first.</p>}
    {!nodeId && <label>Selected node<select value={selected} onChange={event => {
      setSelected(event.target.value); setConfirmed(false); setResult(null);
    }}>
      <option value="">Select a node</option>
      {nodes.map(n => <option key={n.id} value={n.id}>{n.name} · {n.type} · {n.id}</option>)}
    </select></label>}
    <label>Sample trigger input (optional)
      <textarea rows={3} placeholder="Leave blank to use sample outputs or the trigger default"
        value={input} onChange={event => { setInput(event.target.value); setResult(null); setConfirmed(false); }} />
    </label>
    <label>Synthetic sample outputs by node ID (no secrets)
      <textarea rows={5} value={samples} onChange={event => { setSamples(event.target.value); setResult(null); setConfirmed(false); }} />
    </label>
    {warning && <label><input type="checkbox" checked={confirmed}
      onChange={event => setConfirmed(event.target.checked)} /> {warning}</label>}
    <div className="flow-actions">
      <button className="primary-button" disabled={!node || (Boolean(warning) && !confirmed)}
        onClick={submit}>{busy ? "Testing…" : nodeId ? "Test Node" : "Run Test"}</button>
      <button disabled={!result} onClick={() => setResult(null)}>Clear Results</button>
      {!nodeId && <button onClick={() => { setOpen(false); setConfirmed(false); setResult(null); }}>Close</button>}
    </div>
    {result && <div>
      <p role="status">{result.status} · {result.duration_ms ?? "—"} ms</p>
      {result.error && <p role="alert">{result.error}</p>}
      <h3>Resolved input</h3><pre>{JSON.stringify(result.input, null, 2)}</pre>
      <h3>Sanitized output</h3><pre>{JSON.stringify(result.output, null, 2)}</pre>
      {result.usage && <pre>{JSON.stringify(result.usage, null, 2)}</pre>}
    </div>}
  </fieldset>;
}
