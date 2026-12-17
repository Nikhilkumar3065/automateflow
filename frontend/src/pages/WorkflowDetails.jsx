import WorkflowCanvas from "../components/WorkflowCanvas";
import { useBlocker } from "react-router-dom";
import { useEffect, useEffectEvent, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import WorkflowForm, { WorkflowStatus } from "../components/WorkflowForm";
import useWorkflowRequest from "../hooks/useWorkflowRequest";
import * as service from "../services/workflowService";
import TriggerPanel from "../components/TriggerPanel";
import StepTestPanel from "../components/StepTestPanel";
import Copilot from "../components/Copilot";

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
  const [testing, setTesting] = useState(false);
  const [view, setView] = useState(null);
  const [draft, setDraft] = useState("");
  const [original, setOriginal] = useState("");
  const [summary, setSummary] = useState("");
  const { busy, error, message, setMessage, setError, run } = useWorkflowRequest();
  const [advanced, setAdvanced] = useState(false);
  const [invalid, setInvalid] = useState("");
  const [revision, setRevision] = useState(0);
  const dirty = !!invalid || draft !== original || !!summary;
  const selected = versions.find(item => item.version_number === flow?.active_version);

  useBlocker(() => dirty && !window.confirm("Discard unsaved definition changes?"));
  useEffect(() => {
    if (!dirty) return;
    function warn(event) {
      event.preventDefault();
      event.returnValue = true;
    }
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  function resetEditor() {
    setInvalid("");
    setAdvanced(false);
    setRevision(value => value + 1);
  }

  function loadDraft(version) {
    resetEditor();
    const text = format(version);
    setDraft(text);
    setOriginal(text);
    setSummary("");
    setView(null);
  }

  async function load() {
    const [info, list] = await Promise.all([service.getWorkflow(id), service.getVersions(id)]);
    const latest = list.data[0];
    loadDraft(latest ? (await service.getVersion(id, latest.id)).data : { nodes: [], edges: [] });
    setFlow(info.data);
    setVersions(list.data);
  }

  const initialLoad = useEffectEvent(() => {
    run(async () => {
      await load();
      if (location.state?.accepted) {
        setMessage("Saved corrected draft v" + location.state.accepted + ". Activate manually after review.");
        setHistory(true);
        navigate(location.pathname, { replace: true, state: null });
      }
      if (location.state?.created) {
        setMessage("Workflow created. Add a trigger and save your first version.");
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

  function submit(save, visual = false) {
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
        if (result.data.valid) {
          if (visual) resetEditor();
          setMessage("Definition is valid.");
        }
      }
    });
  }

  function activate(version) {
    if (version && !window.confirm("Activate saved version " + version.version_number +
      "? New runs will use this version.")) return;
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
    <fieldset className="flows" disabled={busy || testing}>
      <div className="flow-actions">
        <button onClick={() => navigate("/workflows")}>Back</button>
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
        <Copilot key={view?.id ?? "draft"} flowId={id} draft={draft} view={view} invalid={invalid}
          apply={definition => {
            if (!discard()) return false;
            resetEditor();
            editText(format(definition));
            setSummary("Copilot draft · " + definition.name);
            return true;
          }} />
        {view && <section className="dashboard-panel">
          <h2>Viewing version {view.version_number} · Read only</h2>
          <p>{view.change_summary} · {new Date(view.created_at).toLocaleString()}</p>
          <div className="flow-actions">
            <button onClick={() => setView(null)}>Return to draft</button>
            <button disabled={dirty || (flow.is_active && flow.active_version === view.version_number)}
              onClick={() => activate(view)}>Activate v{view.version_number}</button>
            <button disabled={flow.latest_version === view.version_number}
              onClick={() => restore(view)}>Restore as new draft</button>
          </div>
          {dirty && <p>Your unsaved draft is preserved. Return to save it before activation.</p>}
          <WorkflowCanvas readOnly key={view.id} draft={format(view)} />
          <details><summary>Version JSON</summary><pre>{format(view)}</pre></details>
        </section>}
        <section className="dashboard-panel" hidden={!!view}>
          <h2>Current draft {dirty && "· Unsaved changes"}</h2>
          {advanced ? <textarea className="definition" aria-label="Current draft JSON" spellCheck={false}
            value={draft} onChange={event => editText(event.target.value)} /> :
            <div inert={busy}><WorkflowCanvas id={id} testing={testing} setTesting={setTesting} key={revision} draft={draft} editText={editText}
              invalid={invalid} setInvalid={setInvalid} error={error} /></div>}
          <button disabled={!!invalid} onClick={() => advanced ? submit(false, true) : setAdvanced(true)}>
            {advanced ? "Validate and open canvas" : "Advanced JSON"}
          </button>
          <label>Change summary
            <input value={summary} maxLength={500} placeholder="What changed?"
              onChange={event => setSummary(event.target.value)} />
          </label>
          <div className="flow-actions">
            <button onClick={() => {
              if (discard()) {
                resetEditor();
                editText(format(starter));
                setSummary("");
              }
            }}>Load Starter Definition</button>
            <button disabled={!!invalid} onClick={() => submit(false)}>Validate Workflow</button>
            <button className="primary-button" disabled={!!invalid} onClick={() => submit(true)}>Save Draft Version</button>
            <button aria-expanded={history} onClick={() => setHistory(!history)}>Version History ({versions.length})</button>
          </div>
        </section>
        {advanced && !view && !invalid && <StepTestPanel key={draft} id={id} draft={draft} />}
        {history && <section className="dashboard-panel">
          <h2>Version history</h2>
          {!versions.length && <p>No saved versions yet.</p>}
          {dirty && <p>Save or discard your changes before activating a saved version.</p>}
          {versions.map(version => {
            const active = flow.is_active && flow.active_version === version.version_number;
            return <article className="version" key={version.id}>
              <h3>Version {version.version_number} {active && "· Active"} {flow.latest_version === version.version_number && "· Latest"} {view?.id === version.id && "· Viewing"}</h3>
              <p>{version.change_summary} · {new Date(version.created_at).toLocaleString()}</p>
              <div className="flow-actions">
                <button disabled={view?.id === version.id} onClick={() => run(async () => {
                  setView((await service.getVersion(id, version.id)).data);
                  window.scrollTo(0, 0);
                })}>View Version</button>
                <button disabled={dirty || active} onClick={() => activate(version)}>Activate</button>
                <button disabled={version.version_number === flow.latest_version}
                  onClick={() => restore(version)}>Undo to this version</button>
              </div>
            </article>;
          })}
        </section>}
      </>}
    </fieldset>
  );
}
