import { useNavigate, useParams } from "react-router-dom";
import { useState } from "react";
import { retryRun } from "../services/executionService";
import useRuns from "../hooks/useRuns";
import Copilot from "../components/Copilot";

function Result({ item }) {
  return <>
    <p><span className={"run-status " + item.status}>{item.status}</span> · {item.duration_ms ?? "—"} ms</p>
    <p>Started {item.started_at ? new Date(item.started_at).toLocaleString() : "—"}
      {" · Finished "}{item.finished_at ? new Date(item.finished_at).toLocaleString() : "—"}</p>
    {item.error_message && <p role={item.status === "failed" ? "alert" : "note"}>{item.error_message}</p>}
    {item.node_type === "condition" && item.status === "success" &&
      <p>Selected branch · {item.output_data.branch}</p>}
    {item.node_type === "ai" && <p>Operation · {item.input_data.operation}</p>}
    {item.usage && <p>AI calls {item.usage.calls} of {item.max_ai_calls} | Reported tokens
      {" "}{item.usage.input_tokens} in, {item.usage.output_tokens} out (including thinking) |
      Estimated USD {item.usage.estimated_cost_usd} of {item.max_cost_usd} including reservations</p>}
    <h3>Input</h3><pre>{JSON.stringify(item.input_data, null, 2)}</pre>
    <h3>Output</h3><pre>{JSON.stringify(item.output_data, null, 2)}</pre>
  </>;
}

export default function RunDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data, busy, error, refresh } = useRuns(id);
  const row = data?.id === id ? data : null;
  const [sending, setSending] = useState(false);
  const [failure, setFailure] = useState("");
  async function retry() {
    const saved = row.steps.filter(step => step.status === "success").map(step => step.node_name);
    if (!window.confirm(`Retry ${row.failed_node}? Preserve completed steps (${saved.join(", ") || "none"}) and branch choices. Use the only manual cycle, up to ${row.max_attempts} attempts before the original deadline.`)) return;
    setSending(true);
    setFailure("");
    try {
      await retryRun(id);
    } catch (err) {
      setFailure(err.response?.data?.detail || "Unable to retry. Check run status.");
    } finally {
      refresh();
      setSending(false);
    }
  }
  return <div className="flows">
    <div className="page-heading"><h1>Run Details</h1>
      <div className="flow-actions">
        <button onClick={() => navigate("/runs")}>Back to Run History</button>
        <button disabled={busy} onClick={refresh}>Refresh</button>
        {row && <button onClick={() => navigate("/workflows/" + row.workflow_id)}>Open Workflow</button>}
      </div>
    </div>
    {busy && !row && <p role="status">Loading run…</p>}
    {error && <p role="alert">{error}</p>}
    {row && <>
      <section className="dashboard-panel">
        <h2>{row.workflow_name} · v{row.version_number} · {row.trigger_type}</h2>
        <p>{row.id}</p>
        <p>Completed {row.executed_steps} of {row.total_nodes} nodes · Retries scheduled {row.retry_count}
          {" · Latest node attempt "}{row.current_attempt ?? "—"} | Up to {row.max_attempts} attempts per cycle</p>
        <p>Manual retry cycles remaining {row.manual_remaining} | Deadline {row.deadline_at ? new Date(row.deadline_at).toLocaleString() : "Waiting for first claim"}</p>
        {row.status === "failed" && <>
          <button disabled={!row.can_retry || busy || sending} onClick={retry}>Retry from Failed Step</button>
          {row.retry_reason && <p>{row.retry_reason}</p>}
          {failure && <p role="alert">{failure}</p>}
        </>}
        {row.next_attempt_at && <p role="status">Next retry scheduled for {new Date(row.next_attempt_at).toLocaleString()}</p>}
        <p>Recoveries · {row.recovery_count}</p>
        {row.last_recovered_at && <p>Last recovery check · {new Date(row.last_recovered_at).toLocaleString()}
          {" · "}{row.last_recovery_reason}
          {row.interrupted_attempt && " Interrupted attempt " + row.interrupted_attempt}</p>}
        <p>Current node · {row.current_node || "—"} · Failed node · {row.failed_node || "—"}</p>
        {row.status === "queued" && <p>Waiting for the background worker.</p>}
        <Result item={row} />
      </section>
      {row.status === "failed" && <Copilot key={id} runId={id} flowId={row.workflow_id} />}
      <h2>Step attempts ({row.steps.length})</h2>
      {row.steps.map(step => <article key={step.node_id + ":" + step.attempt} className="dashboard-panel">
        <h2>{step.node_name} · {step.node_type} · Attempt {step.attempt}</h2>
        <Result item={step} />
      </article>)}
    </>}
  </div>;
}
