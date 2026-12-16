import { useEffect, useEffectEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import WorkflowForm, { WorkflowStatus } from "../components/WorkflowForm";
import useWorkflowRequest from "../hooks/useWorkflowRequest";
import * as service from "../services/workflowService";

export default function Workflows() {
  const navigate = useNavigate();
  const [flows, setFlows] = useState(null);
  const [editing, setEditing] = useState(null);
  const { busy, error, message, setMessage, run } = useWorkflowRequest();

  async function load() {
    setFlows((await service.getWorkflows()).data);
  }

  const initialLoad = useEffectEvent(() => run(load));
  useEffect(() => { initialLoad(); }, []);

  function save(fields) {
    run(async () => {
      if (editing.id) {
        const { data } = await service.updateWorkflow(editing.id, fields);
        setFlows([data, ...flows.filter(item => item.id !== data.id)]);
        setEditing(null);
        setMessage("Workflow updated.");
      } else {
        const { data } = await service.createWorkflow(fields);
        navigate("/workflows/" + data.id, { state: { created: true } });
      }
    });
  }

  function remove(flow) {
    if (!window.confirm("Delete " + flow.name + " and all its versions?")) return;
    run(async () => {
      await service.deleteWorkflow(flow.id);
      setFlows(flows.filter(item => item.id !== flow.id));
      setMessage("Workflow deleted.");
    });
  }

  return (
    <fieldset className="flows" disabled={busy}>
      <div className="page-heading">
        <div>
          <h1>Workflows</h1>
          <p>Manage definitions, saved versions and activation.</p>
        </div>
        <div className="flow-actions">
          <button onClick={() => run(load)}>Refresh</button>
          {!editing && <button className="primary-button" onClick={() => setEditing({})}>Create Workflow</button>}
        </div>
      </div>
      {error && <p role="alert" className="error-message">{error}</p>}
      <p role="status">{busy ? "Loading…" : message}</p>
      {editing && <WorkflowForm flow={editing} onSave={save} onCancel={() => setEditing(null)} />}
      {flows?.length === 0 && <div className="dashboard-panel empty-state">No workflows yet. Create your first workflow to get started.</div>}
      {flows?.map(flow => (
        <article key={flow.id} className="dashboard-panel">
          <h2>{flow.name}</h2>
          <p>{flow.description}</p>
          <WorkflowStatus flow={flow} />
          <p>Updated {new Date(flow.updated_at).toLocaleString()}</p>
          <div className="flow-actions">
            <button className="primary-button" onClick={() => navigate("/workflows/" + flow.id)}>Open</button>
            <button disabled={!!editing} onClick={() => setEditing(flow)}>Edit</button>
            <button className="danger" disabled={!!editing} onClick={() => remove(flow)}>Delete</button>
          </div>
        </article>
      ))}
    </fieldset>
  );
}
