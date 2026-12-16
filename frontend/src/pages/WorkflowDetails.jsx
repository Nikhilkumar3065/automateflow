import { useEffect, useEffectEvent, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import WorkflowForm, { WorkflowStatus } from "../components/WorkflowForm";
import useWorkflowRequest from "../hooks/useWorkflowRequest";
import * as service from "../services/workflowService";
import TriggerPanel from "../components/TriggerPanel";
import StepTestPanel from "../components/StepTestPanel";

const starter = {
  nodes: [
    { id: "node_1", type: "trigger", name: "Manual Trigger", position: { x: 100, y: 100 },
      config: { trigger_type: "manual", sample_data: { message: "I want to purchase a product" } } },
    { id: "node_2", type: "ai", name: "Classify Message", position: { x: 400, y: 100 },
      config: { operation: "classify", input: "{{node_1.message}}", categories: ["sales", "support", "spam"] } },
  ],
  edges: [{ id: "edge_1", source: "node_1", target: "node_2" }],
};

function format({ nodes, edges }) {
  return JSON.stringify({ nodes, edges }, null, 2);
}

export default function WorkflowDetails() {
  const { id } = useParams();
  return <Details key={id} id={id} />;
}

function Details({ id }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [flow, setFlow] = useState(null);
  const [versions, setVersions] = useState([]);
  const [editing, setEditing] = useState(false);
  const [history, setHistory] = useState(false);
  const [view, setView] = useState(null);
  const [draft, setDraft] = useState("");
  const [original, setOriginal] = useState("");
  const [summary, setSummary] = useState("");
  const { busy, error, message, setMessage, setError, run } = useWorkflowRequest();
  const dirty = draft !== original || !!summary;
  const selected = versions.find(item => item.version_number === flow?.active_version);

  function loadDraft(version) {
    const text = format(version);
    setDraft(text);
    setOriginal(text);
    setSummary("");
    setView(null);
  }

  async function load() {
    const [info, list] = await Promise.all([service.getWorkflow(id), service.getVersions(id)]);
    const latest = list.data[0];
    loadDraft(latest ? (await service.getVersion(id, latest.id)).data : starter);
    setFlow(info.data);
    setVersions(list.data);
  }

  const initialLoad = useEffectEvent(() => {
    run(async () => {
      await load();
      if (location.state?.created) {
        setMessage("Workflow created. Review the starter and save your first version.");
        navigate(location.pathname, { replace: true, state: null });
      }
    });
  });
  useEffect(() => { initialLoad(); }, [id]);

  function discard() {
    return !dirty || window.confirm("Discard unsaved definition changes?");
  }

  function editText(text) {
    setDraft(text);
    setError("");
    setMessage("");
  }

  function update(fields) {
    run(async () => {
      setFlow((await service.updateWorkflow(id, fields)).data);
      setEditing(false);
      setMessage("Details updated.");
    });
  }

  function addVersion(version) {
    loadDraft(version);
    setVersions([version, ...versions]);
    setFlow({ ...flow, latest_version: version.version_number });
    setHistory(true);
    setMessage("Saved version " + version.version_number + ". Activation unchanged.");
  }

  function submit(save) {
    run(async () => {
      let data;
      try {
        data = JSON.parse(draft);
      } catch {
        setError("Invalid JSON. Check quotes, brackets and commas.");
        return;
      }
      if (!data || typeof data !== "object" || Array.isArray(data)) {
        setError("Enter a JSON object containing nodes and edges.");
        return;
      }
      if (save) {
        addVersion((await service.saveVersion(id, { ...data, change_summary: summary })).data);
      } else {
        const result = await service.validateWorkflow(id, data);
        if (result.data.valid) setMessage("Definition is valid.");
      }
    });
  }

  function activate(version) {
    run(async () => {
      const result = version ? await service.activateWorkflow(id, version.id)
        : await service.deactivateWorkflow(id);
      setFlow(result.data);
      setMessage(version ? "Activated version " + version.version_number + "." : "Workflow deactivated.");
    });
  }

  function restore(version) {
    if (!window.confirm("Restore version " + version.version_number +
        " as a new draft? Unsaved changes will be discarded.")) return;
    run(async () => addVersion((await service.restoreVersion(id, version.id)).data));
  }

  return (
    <fieldset className="flows" disabled={busy}>
      <div className="flow-actions">
        <button onClick={() => discard() && navigate("/workflows")}>Back</button>
        <button onClick={() => discard() && run(load)}>Refresh</button>
      </div>
      {flow && <>
        <div className="page-heading">
          <div><h1>{flow.name}</h1><p>{flow.description}</p></div>
          <div className="flow-actions">
            <button onClick={() => setEditing(true)} disabled={editing}>Edit Details</button>
            {flow.is_active && <button onClick={() => activate(null)}>Deactivate</button>}
          </div>
        </div>
        <WorkflowStatus flow={flow} />
        {selected && <TriggerPanel key={selected.id + "-" + flow.is_active} flow={flow}
          version={selected.id} discard={discard} />}
        {editing && <WorkflowForm flow={flow} onSave={update} onCancel={() => setEditing(false)} />}
      </>}
      {error && <p className="error-message" role="alert">{error}</p>}
      <p role="status">{busy ? "Loading…" : message}</p>
      {flow && <>
        <section className="dashboard-panel">
          <h2>Current draft {dirty && "· Unsaved changes"}</h2>
          <p>Temporary JSON editor until the Phase 3 visual canvas. Use credential_id for authentication. Only valid definitions can be saved.</p>
          <textarea className="definition" aria-label="Current draft JSON" spellCheck={false}
            value={draft} onChange={event => editText(event.target.value)} />
          <label>Change summary
            <input value={summary} maxLength={500} placeholder="What changed?"
              onChange={event => setSummary(event.target.value)} />
          </label>
          <div className="flow-actions">
            <button onClick={() => {
              if (discard()) {
                editText(format(starter));
                setSummary("");
              }
            }}>Load Starter Definition</button>
            <button onClick={() => submit(false)}>Validate</button>
            <button className="primary-button" onClick={() => submit(true)}>Save Version</button>
            <button aria-expanded={history} onClick={() => setHistory(!history)}>Version History ({versions.length})</button>
          </div>
        </section>
        <StepTestPanel key={draft} id={id} draft={draft} />
        {history && <section className="dashboard-panel">
          <h2>Version history</h2>
          {!versions.length && <p>No saved versions yet.</p>}
          {dirty && <p>Save or discard your changes before activating a saved version.</p>}
          {versions.map(version => {
            const active = flow.is_active && flow.active_version === version.version_number;
            return <article className="version" key={version.id}>
              <h3>Version {version.version_number} {active && "· Active"}</h3>
              <p>{version.change_summary} · {new Date(version.created_at).toLocaleString()}</p>
              <div className="flow-actions">
                <button onClick={() => run(async () => setView((await service.getVersion(id, version.id)).data))}>View Version</button>
                <button disabled={dirty || active} onClick={() => activate(version)}>Activate</button>
                <button disabled={version.version_number === flow.latest_version}
                  onClick={() => restore(version)}>Restore Version</button>
              </div>
              {view?.id === version.id && <textarea className="definition" readOnly
                aria-label="Read-only version JSON" value={format(view)} />}
            </article>;
          })}
        </section>}
      </>}
    </fieldset>
  );
}
