import test from "node:test";
import assert from "node:assert/strict";
import { copilotRequest } from "../src/components/copilotRequest.js";

test("explanation uses selected history or local edits", () => {
  const state = { flowId: 1, draft: '{"nodes":[]}' };
  assert.deepEqual(copilotRequest("explain", state), { workflow_id: 1, definition: { nodes: [] } });
  state.view = { id: 2 };
  assert.deepEqual(copilotRequest("explain", state), { workflow_id: 1, version_id: 2 });
});

test("decisions send only the server proposal ID", () => {
  for (const action of ["accept-fix", "reject-fix"]) {
    assert.deepEqual(copilotRequest(action, { proposal: "id", draft: "edited" }), { proposal_id: "id" });
  }
});
