import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import useWorkflowRequest from "../hooks/useWorkflowRequest";
import { getVersion } from "../services/workflowService";
import { getSchedule, getWebhookUrl, runWorkflow } from "../services/executionService";

export default function TriggerPanel({ flow, version, discard }) {
  const [config, setConfig] = useState(null);
  const [schedule, setSchedule] = useState(null);
  const [input, setInput] = useState(null);
  const [queued, setQueued] = useState(null);
  const [url, setUrl] = useState("");
  const navigate = useNavigate();
  const { run, busy, message, error, setMessage, setError } = useWorkflowRequest();

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const result = await getVersion(flow.id, version);
        const trigger = result.data.nodes.find(node => node.type === "trigger").config;
        if (controller.signal.aborted) return;
        setConfig(trigger);
        if (trigger.trigger_type === "schedule") {
          const response = await getSchedule(flow.id);
          if (!controller.signal.aborted) setSchedule(response.data);
        }
      } catch {
        if (!controller.signal.aborted) setError("Trigger information unavailable. Refresh the workflow.");
      }
    }
    load();
    return () => controller.abort();
  }, [flow.id, version, setError]);

  function submit() {
    run(async () => {
      let data;
      try { data = JSON.parse(input); } catch {
        setError("Enter valid JSON.");
        return;
      }
      if (!data || typeof data !== "object" || Array.isArray(data)) {
        setError("Sample input must be a JSON object.");
        return;
      }
      setQueued((await runWorkflow(flow.id, data)).data);
      setInput(null);
    });
  }

  if (!error && (!config || (!flow.is_active && config.trigger_type !== "schedule"))) return null;
  return (
    <fieldset className="dashboard-panel trigger-panel" disabled={busy}>
      <h2>{config?.trigger_type} trigger · v{flow.active_version}</h2>
      <p>Start the separate worker with <code>python manage.py run_worker</code> to process queued runs.</p>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      {flow.is_active && config?.trigger_type === "manual" && <>
        {input === null ? <button className="primary-button" onClick={() => {
          setQueued(null);
          setInput(JSON.stringify(config.sample_data, null, 2));
        }}>Run Workflow</button> : <>
          <label>Sample Input JSON
            <textarea rows={6} value={input} onChange={event => setInput(event.target.value)} />
          </label>
          <div className="flow-actions">
            <button className="primary-button" onClick={submit}>Run Workflow</button>
            <button onClick={() => { setInput(null); setError(""); }}>Cancel</button>
          </div>
        </>}
        {queued && <div className="flow-actions">
          <span>Run {queued.run_id} · {queued.status} · v{queued.version_number}</span>
          <button onClick={() => discard() && navigate("/runs/" + queued.run_id)}>View Run</button>
        </div>}
      </>}
      {flow.is_active && config?.trigger_type === "webhook" && <>
        <p>Show and copy this private URL. Use one key per event. Repeating the same key and JSON
          returns the original run. Changing the JSON with that key returns HTTP 409.
          Without a key or event_id, identical JSON shares one run for 60 seconds.
          Use different keys for intentional repeats.</p>
        {url ? <>
          <code>{url}</code>
          <div className="flow-actions">
            <button onClick={() => run(async () => {
              try { await navigator.clipboard.writeText(url); setMessage("Copied."); }
              catch { setError("Clipboard unavailable. Select and copy the URL manually."); }
            })}>Copy Webhook URL</button>
            <button onClick={() => { setUrl(""); setMessage(""); setError(""); }}>Hide Webhook URL</button>
          </div>
        </> : <button onClick={() => run(async () => setUrl((await getWebhookUrl(flow.id)).data.url))}>Show Webhook URL</button>}
        <p>After copying the URL, run this in PowerShell.</p>
        <pre>{`$body = @{ message = "Testing webhook execution" } | ConvertTo-Json
$headers = @{ "Idempotency-Key" = "duplicate-demo-001" }
Invoke-RestMethod -Uri (Get-Clipboard) -Method Post -Headers $headers -ContentType "application/json" -Body $body`}</pre>
      </>}
      {config?.trigger_type === "schedule" && <>
        {schedule && <>
          <p>{schedule.is_enabled ? "Enabled" : "Disabled"} · Every {schedule.interval_seconds} seconds</p>
          <p>Next run · {schedule.is_enabled && schedule.next_run_at ? new Date(schedule.next_run_at).toLocaleString() : "—"}</p>
          <p>Last accepted occurrence · {schedule.last_run_at ? new Date(schedule.last_run_at).toLocaleString() : "—"}</p>
        </>}
        <button onClick={() => run(async () => setSchedule((await getSchedule(flow.id)).data))}>Refresh Schedule</button>
      </>}
    </fieldset>
  );
}
