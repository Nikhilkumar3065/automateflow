import { useNavigate } from "react-router-dom";
import useRuns from "../hooks/useRuns";

export default function RunHistory() {
  const navigate = useNavigate();
  const { data, busy, error, refresh } = useRuns();
  return <div className="flows">
    <div className="page-heading">
      <div><h1>Run History</h1><p>Your 100 most recent executions.</p></div>
      <button disabled={busy} onClick={refresh}>Refresh</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {busy && <p role="status">Loading runs…</p>}
    {data?.length === 0 && <p className="empty-state">No runs yet. Start an active workflow to see its history.</p>}
    {data?.map(row => <article className="dashboard-panel" key={row.id}>
      <h2>{row.workflow_name} · v{row.version_number}</h2>
      <p>{row.id} · {row.trigger_type} · <span className={"run-status " + row.status}>{row.status}</span></p>
      <p>Created {new Date(row.created_at).toLocaleString()} · Started {row.started_at ? new Date(row.started_at).toLocaleString() : "—"}
        {" · Finished "}{row.finished_at ? new Date(row.finished_at).toLocaleString() : "—"}
        {" · "}{row.duration_ms ?? "—"} ms</p>
      {row.retry_count > 0 && <p>Retries scheduled · {row.retry_count}
        {row.next_attempt_at && " · Next retry " + new Date(row.next_attempt_at).toLocaleString()}</p>}
      <button onClick={() => navigate("/runs/" + row.id)}>View Run</button>
    </article>)}
  </div>;
}
