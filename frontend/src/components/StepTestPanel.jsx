import { useState } from "react";
import { testStep } from "../services/executionService";

const warnings = {
  http: "Make a real HTTP request. This may change external data.",
  email: "Send a real message to local Mailpit.",
  ai: "Contact Gemini. This may incur an API charge.",
};

export default function StepTestPanel({ id, draft }) {
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState("");
  const [samples, setSamples] = useState("{}");
  const [input, setInput] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  let definition;
  try { definition = JSON.parse(draft); } catch { definition = null; }
  const nodes = Array.isArray(definition?.nodes) ? definition.nodes.filter(n =>
    typeof n?.id === "string" && typeof n.name === "string" && typeof n.type === "string") : [];
  const node = nodes.find(n => n.id === selected);
  const warning = node && warnings[node.type];

  async function submit() {
    setBusy(true);
    setResult(null);
    try {
      const payload = {
        nodes, edges: definition.edges, node_id: selected,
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
      setBusy(false);
    }
  }

  if (!open) return <button onClick={() => setOpen(true)}>Test Step</button>;
  return <fieldset className="dashboard-panel trigger-panel" disabled={busy}>
    <h2>Test Step</h2>
    <p>Test one node from this draft using sample data. Storage only previews a record.</p>
    {!nodes.length && <p role="alert">Enter a definition with named nodes first.</p>}
    <label>Selected node<select value={selected} onChange={event => {
      setSelected(event.target.value); setConfirmed(false); setResult(null);
    }}>
      <option value="">Select a node</option>
      {nodes.map(n => <option key={n.id} value={n.id}>{n.name} · {n.type} · {n.id}</option>)}
    </select></label>
    <label>Sample trigger input (optional)
      <textarea rows={3} placeholder="Leave blank to use sample outputs or the trigger default"
        value={input} onChange={event => setInput(event.target.value)} />
    </label>
    <label>Sample outputs by node ID
      <textarea rows={5} value={samples} onChange={event => setSamples(event.target.value)} />
    </label>
    {warning && <label><input type="checkbox" checked={confirmed}
      onChange={event => setConfirmed(event.target.checked)} /> {warning}</label>}
    <div className="flow-actions">
      <button className="primary-button" disabled={!node || (Boolean(warning) && !confirmed)}
        onClick={submit}>{busy ? "Testing…" : "Run Test"}</button>
      <button onClick={() => setResult(null)}>Clear Results</button>
      <button onClick={() => { setOpen(false); setConfirmed(false); setResult(null); }}>Close</button>
    </div>
    {result && <div>
      <p role="status">{result.status} · {result.duration_ms ?? "—"} ms</p>
      {result.error && <p role="alert">{result.error}</p>}
      <h3>Resolved input</h3><pre>{JSON.stringify(result.input, null, 2)}</pre>
      <h3>Output</h3><pre>{JSON.stringify(result.output, null, 2)}</pre>
      {result.usage && <pre>{JSON.stringify(result.usage, null, 2)}</pre>}
    </div>}
  </fieldset>;
}
