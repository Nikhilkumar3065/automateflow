import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import { copilotRequest } from "./copilotRequest";

export default function Copilot({ flowId, draft, view, apply, invalid, runId }) {
  const navigate = useNavigate();
  const [prompt, setPrompt] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [usage, setUsage] = useState([]);
  const proposal = result?.proposal_id;
  const diff = result?.diff;

  async function send(action) {
    setBusy(true);
    setError("");
    if (!proposal) {
      setResult(null);
      setUsage([]);
    }
    try {
      const payload = copilotRequest(action, { prompt, flowId, draft, view, runId, proposal });
      const { data } = await api.post("copilot/" + action + "/", payload, { timeout: 75000 });
      if (action === "accept-fix") {
        navigate("/workflows/" + flowId, { state: { accepted: data.version_number } });
        return;
      }
      if (action === "reject-fix") {
        setResult({ explanation: "Proposal rejected. Versions unchanged." });
        return;
      }
      setUsage(data.usage);
      setResult({ ...data, source: action === "explain" && !view ? draft : null });
    } catch (err) {
      const data = err.response?.data;
      if (!proposal) setUsage(data?.usage ?? []);
      setError(err instanceof SyntaxError ? "Correct the draft JSON first." :
        data?.detail || data?.errors?.join(" ") || "Copilot unavailable. Check your connection.");
    } finally {
      setBusy(false);
    }
  }

  return <fieldset className="dashboard-panel trigger-panel" disabled={busy}>
    <h2>Copilot</h2>
    <p>Uses Gemini and may incur charges. Keep private information out of prompts and samples.</p>
    {runId ? <div className="flow-actions">
      <button disabled={!!proposal} onClick={() => send("explain-failure")}>Explain Failure</button>
      <button disabled={!!proposal} onClick={() => send("propose-fix")}>Suggest Fix</button>
    </div> : <>
      {!view && <label>Describe your workflow
        <textarea rows={3} value={prompt} maxLength={4000} onChange={e => setPrompt(e.target.value)} />
      </label>}
      <div className="flow-actions">
        {!view && <button disabled={!prompt.trim()} onClick={() => send("generate")}>Generate Workflow</button>}
        <button disabled={!view && (!!invalid || !draft)} onClick={() => send("explain")}>Explain Workflow</button>
      </div>
    </>}
    {busy && <p role="status">Working…</p>}
    {error && <p role="alert">{error}</p>}
    {result && <>
      <h3>{result.selection || result.definition?.name || (diff ? "Proposed fix from v" + result.base : "Review")}</h3>
      {result.source && draft !== result.source && <p>Draft changed since this explanation.</p>}
      <p>{result.definition?.description}</p>
      <p>{result.explanation}</p>
      {["evidence", "likely_cause", "next_action", "retry_advice", "configuration_advice", "reason",
        "assumptions", "warnings", "missing"].map(key => result[key]?.length > 0 &&
          <div key={key}><strong>{key.replaceAll("_", " ")}</strong>
            <p>{[result[key]].flat().join(" ")}</p></div>)}
      {diff ? <>
        <p>{diff.validation} · Modified {diff.node} only. No nodes added or removed. Connections unchanged.</p>
        <h3>Original configuration</h3><pre>{JSON.stringify(diff.before, null, 2)}</pre>
        <h3>Proposed configuration</h3><pre>{JSON.stringify(diff.after, null, 2)}</pre>
        <div className="flow-actions">
          <button onClick={() => send("accept-fix")}>Accept Fix</button>
          <button onClick={() => send("reject-fix")}>Reject Fix</button>
        </div>
      </> : result.definition && <>
        <p>{result.missing.length ? "Incomplete proposal · setup required" : "Local proposal · review before saving"}</p>
        <div className="flow-actions">
          <button onClick={() => {
            if (apply(result.definition)) {
              setResult(result.missing.length ? {
                explanation: "Incomplete draft. Resolve the following before saving.",
                missing: result.missing,
              } : null);
            }
          }}>Apply to Canvas</button>
          <button onClick={() => setResult(null)}>Discard</button>
        </div>
      </>}
    </>}
    {usage.map((call, i) => <p key={i}>{call.model} · Tokens {call.input_tokens ?? "?"} in,
      {" "}{call.output_tokens ?? "?"} out, {call.thought_tokens ?? "?"} thinking ·
      USD {call.estimated_cost} {call.reserved ? "reserved" : "estimated"}</p>)}
  </fieldset>;
}
