import { useEffect, useEffectEvent, useState } from "react";
import * as service from "../services/credentialService";
import useWorkflowRequest from "../hooks/useWorkflowRequest";

const fields = { api_key: ["api_key"], bearer_token: ["token"], basic_auth: ["username", "password"] };

export default function Credentials() {
  const [items, setItems] = useState(null);
  const [form, setForm] = useState(null);
  const { busy, error, message, run, setMessage } = useWorkflowRequest();
  async function load() {
    setItems((await service.listCredentials()).data);
  }
  const init = useEffectEvent(() => run(load));
  useEffect(() => { init(); }, []);

  function save(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const kind = form.credential_type;
    const body = { name: data.get("name"), credential_type: kind };
    if (!form.id || form.replace) {
      body.secret = {};
      for (const field of fields[kind]) body.secret[field] = data.get(field);
    }
    run(async () => {
      const response = form.id ? await service.editCredential(form.id, body) : await service.createCredential(body);
      setItems([response.data, ...items.filter(item => item.id !== form.id)]);
      setForm(null);
      setMessage("Credential saved.");
    });
  }

  function remove(item) {
    if (!window.confirm("Delete credential " + item.name + "?")) return;
    run(async () => {
      await service.deleteCredential(item.id);
      setItems(items.filter(row => row.id !== item.id));
      setMessage("Credential deleted.");
    });
  }

  return <fieldset className="flows" disabled={busy}>
    <div className="page-heading">
      <div><h1>Credentials</h1><p>Use credential_id in HTTP nodes. Stored secrets stay hidden.</p></div>
      <div className="flow-actions">
        <button onClick={() => run(load)}>Refresh</button>
        <button className="primary-button" disabled={!!form || !items}
          onClick={() => setForm({ credential_type: "api_key" })}>Add Credential</button>
      </div>
    </div>
    {error && <p role="alert">{error}</p>}
    <p role="status">{busy ? "Loading…" : message}</p>
    {form && <form className="dashboard-panel" onSubmit={save} autoComplete="off">
      <label>Name<input name="name" defaultValue={form.name} required maxLength={150} /></label>
      <label>Type<select disabled={!!form.id} value={form.credential_type}
        onChange={event => setForm({ ...form, credential_type: event.target.value })}>
        <option value="api_key">API key</option><option value="bearer_token">Bearer token</option>
        <option value="basic_auth">Basic authentication</option>
      </select></label>
      {(!form.id || form.replace) && fields[form.credential_type].map(field =>
        <label key={field}>{field.replace("_", " ")}
          <input name={field} required type={field === "username" ? "text" : "password"} autoComplete="new-password" />
        </label>)}
      <div className="flow-actions">
        <button className="primary-button">Save Credential</button>
        <button type="button" onClick={() => setForm(null)}>Cancel</button>
      </div>
    </form>}
    {items?.length === 0 && <p>No credentials saved.</p>}
    {items?.map(item => <article key={item.id} className="dashboard-panel">
      <h2>{item.name} · ID {item.id}</h2>
      <p>{item.credential_type} · Created {new Date(item.created_at).toLocaleString()} · Updated {new Date(item.updated_at).toLocaleString()}</p>
      <div className="flow-actions">
        <button disabled={!!form} onClick={() => setForm(item)}>Edit</button>
        <button disabled={!!form || !fields[item.credential_type]} onClick={() => setForm({ ...item, replace: true })}>Replace Secret</button>
        <button disabled={!!form} className="danger" onClick={() => remove(item)}>Delete</button>
      </div>
    </article>)}
  </fieldset>;
}
