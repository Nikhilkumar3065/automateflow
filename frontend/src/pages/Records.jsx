import { useEffect, useEffectEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getRecord, listRecords } from "../services/recordService";
import useWorkflowRequest from "../hooks/useWorkflowRequest";

export default function Records() {
  const navigate = useNavigate();
  const [items, setItems] = useState(null);
  const [filter, setFilter] = useState("");
  const [detail, setDetail] = useState(null);
  const { busy, error, run } = useWorkflowRequest();

  function load(collection) {
    run(async () => {
      setDetail(null);
      setItems((await listRecords(collection)).data);
    });
  }
  const init = useEffectEvent(() => load(""));
  useEffect(() => { init(); }, []);

  return <fieldset className="flows" disabled={busy}>
    <div className="page-heading">
      <div><h1>Records</h1><p>Latest 100 records saved by storage steps.</p></div>
      <button onClick={() => load(filter)}>Refresh</button>
    </div>
    <form className="flow-actions" onSubmit={event => { event.preventDefault(); load(filter); }}>
      <label>Collection<input value={filter} onChange={event => setFilter(event.target.value)} /></label>
      <button className="primary-button">Filter by collection</button>
      <button type="button" onClick={() => { setFilter(""); load(""); }}>Clear Filter</button>
    </form>
    {busy && <p role="status">Loading records…</p>}
    {error && <p role="alert">{error}</p>}
    {items?.length === 0 && <p>No matching records.</p>}
    {items?.map(row => <article key={row.id} className="dashboard-panel">
      <h2>{row.collection} · #{row.id}</h2>
      <p>{row.workflow_name} · {row.node_id} · {new Date(row.created_at).toLocaleString()}</p>
      <p>Run {row.run_id}</p>
      {detail?.id === row.id && <pre>{JSON.stringify(detail.data, null, 2)}</pre>}
      <div className="flow-actions">
        {detail?.id === row.id ? <button onClick={() => setDetail(null)}>Close</button>
          : <button onClick={() => run(async () => setDetail((await getRecord(row.id)).data))}>View Record</button>}
        <button onClick={() => navigate("/runs/" + row.run_id)}>View Run</button>
      </div>
    </article>)}
  </fieldset>;
}
