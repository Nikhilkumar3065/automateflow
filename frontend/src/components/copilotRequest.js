export function copilotRequest(action, { prompt, flowId, draft, view, runId, proposal }) {
  if (action === "generate") return { prompt };
  if (action === "explain") return view
    ? { workflow_id: flowId, version_id: view.id }
    : { workflow_id: flowId, definition: JSON.parse(draft) };
  if (action === "accept-fix" || action === "reject-fix") return { proposal_id: proposal };
  return { run_id: runId };
}
