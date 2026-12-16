export default function WorkflowForm({ flow, onSave, onCancel }) {
  function submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    onSave({ name: fields.get("name").trim(), description: fields.get("description") });
  }

  return (
    <form className="dashboard-panel" onSubmit={submit}>
      <h2>{flow.id ? "Edit details" : "New workflow"}</h2>
      <label>Workflow name
        <input required pattern=".*\S.*" name="name" maxLength={200} defaultValue={flow.name} />
      </label>
      <label>Description
        <textarea name="description" maxLength={4000} defaultValue={flow.description} />
      </label>
      <div className="flow-actions">
        <button className="primary-button">{flow.id ? "Save Changes" : "Create Workflow"}</button>
        <button type="button" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export function WorkflowStatus({ flow }) {
  return (
    <div className="flow-actions">
      <span className={flow.is_active ? "run-status success" : "run-status"}>
        {flow.is_active ? "Active" : "Inactive"}
      </span>
      <span>Latest {flow.latest_version ? "v" + flow.latest_version : "—"}</span>
      <span>Active {flow.is_active ? "v" + flow.active_version : "—"}</span>
    </div>
  );
}
