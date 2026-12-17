from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from credentials.models import Credential
from engine.executor import claim_run, execute_run
from executions.models import StoredRecord
from executions.services import queue_run
from workflows.models import Workflow
from .test_workflow_validation import node, edge


class ActionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create(username="one")
        self.other = User.objects.create(username="two")
        self.client.force_authenticate(self.owner)
        self.flow = Workflow.objects.create(owner=self.owner, name="Demo")
        self.path = f"/api/workflows/{self.flow.pk}/test-step/"
        self.start = node("start", "trigger", trigger_type="manual", sample_data={"x": 5})
        self.secret = {"name": "Demo", "credential_type": "api_key", "secret": {"api_key": "private-value"}}
        self.url = "/api/credentials/"

    def create(self):
        response = self.client.post(self.url, self.secret, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("private-value", str(response.data))
        return Credential.objects.get(pk=response.data["id"])

    def test_create_edit_replace(self):
        item = self.create()
        path = self.url + str(item.pk) + "/"
        self.assertNotIn("private-value", item.encrypted_data)
        self.assertEqual(item.get_secret(), self.secret["secret"])
        for url in [path, self.url]:
            text = str(self.client.get(url).data)
            self.assertNotIn("encrypted_data", text)
            self.assertNotIn("private-value", text)
        original = item.encrypted_data
        self.client.patch(path, {"name": "updated"}, format="json")
        item.refresh_from_db()
        self.assertEqual((item.name, item.encrypted_data), ("updated", original))
        self.client.patch(path, {"secret": {"api_key": "replacement"}}, format="json")
        item.refresh_from_db()
        self.assertEqual(item.get_secret()["api_key"], "replacement")
        self.assertEqual(self.client.delete(path).status_code, 204)

    def test_referenced_credential(self):
        item = self.create()
        self.flow.versions.create(version_number=1, nodes=[node("h", "http", credential_id=item.pk)])
        self.assertEqual(self.client.delete(self.url + str(item.pk) + "/").status_code, 409)

    def test_credential_access(self):
        item = self.create()
        path = self.url + str(item.pk) + "/"
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get(self.url).data, [])
        self.assertEqual(self.client.patch(path, {"name": "bad"}).status_code, 404)
        self.assertEqual(self.client.delete(path).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def step(self, action, **extra):
        return self.client.post(self.path, {
            "nodes": [self.start, action], "edges": [edge("start", "a")],
            "node_id": "a", **extra,
        }, format="json")

    def test_owner_secret_in_samples_and_runtime(self):
        import base64
        from urllib.parse import quote
        value = "synthetic/value+key"
        self.secret["secret"]["api_key"] = value
        self.create()
        self.flow.active_version = self.flow.versions.create(version_number=1, nodes=[self.start])
        self.flow.is_active = True
        self.flow.save()
        for text in (value, quote(value, safe=""), base64.b64encode(value.encode()).decode()):
            response = self.step(node("a", mapping={"value": "{{start.x}}"}), input_data={"x": text})
            self.assertNotIn(text, str(response.data))
            run = queue_run(self.flow, "manual", {"x": text})
            execute_run(claim_run("worker"))
            run.refresh_from_db()
            self.assertEqual(run.input_data["x"], "[REDACTED]")
            self.assertEqual(run.status, "success")
            self.assertNotIn(text, str(run.output_data))
            self.assertNotIn(text, str(self.client.get(f"/api/runs/{run.pk}/").data))

    def test_empty_credential_cannot_authenticate_or_hide_another_secret(self):
        from engine.steps.http import credentials
        from engine.validator import validate_workflow
        from executions.services import RunError
        empty = Credential.objects.create(owner=self.owner, name="Empty", credential_type="api_key")
        self.create()
        with self.assertRaises(RunError):
            credentials(empty.pk, self.owner)
        graph = {"nodes": [self.start], "edges": []}
        self.assertEqual(validate_workflow(graph, self.owner), [])
        self.start["config"]["sample_data"]["text"] = "private-value"
        self.assertTrue(validate_workflow(graph, self.owner))

    def test_draft_only(self):
        result = self.step(node("a", mapping={"n": "{{start.x}}"}), sample_outputs={"start": {"x": False}})
        self.assertIs(result.data["output"]["n"], False)
        self.assertFalse(self.flow.versions.exists())
        self.assertFalse(self.flow.runs.exists())
        self.flow.refresh_from_db()
        self.assertFalse(self.flow.is_active)

    def test_preview_and_condition(self):
        result = self.step(node("a", "storage", collection="orders", data={"n": "{{start.x}}"}))
        self.assertTrue(result.data["output"]["preview"])
        self.assertFalse(StoredRecord.objects.exists())
        result = self.step(node("a", "condition", left="{{start.x}}", operator="equals", right=5))
        self.assertTrue(result.data["output"]["result"])

    def test_trigger_test(self):
        result = self.client.post(self.path, {"nodes": [self.start], "node_id": "start",
                                              "input_data": {"message": "Hi"}}, format="json")
        self.assertEqual(result.data["output"], {"message": "Hi"})

    def test_missing_and_access(self):
        action = node("a", mapping={"n": "{{start.no}}"})
        self.assertIn("Missing", self.step(action).data["error"])
        self.client.force_authenticate(self.other)
        self.assertEqual(self.step(action).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.step(action).status_code, 401)

    def test_foreign_credential(self):
        item = self.create()
        item.owner = self.other
        item.save()
        result = self.step(node("a", "http", method="GET", url="https://example.org", credential_id=item.pk),
                           confirm=True)
        self.assertIn("Credential", result.data["error"])

    def test_untrusted_host_cannot_receive_credential(self):
        item = self.create()
        action = node("a", "http", method="GET", url="https://{{start.host}}/", credential_id=item.pk)
        result = self.step(action, confirm=True)
        self.assertIn("fixed host", result.data["error"])

    def test_failed_selected_action(self):
        nodes = [node("c", "condition", left=1, operator="equals", right=1),
                 node("bad", "email", to="bad", subject="Hi", body="Hi"),
                 node("other", mapping={})]
        run = self.execute(nodes, [edge("start", "c"), edge("c", "bad", "true"),
                                   edge("c", "other", "false")])
        self.assertEqual((run.status, run.failed_node), ("failed", "bad"))

    def test_confirmation(self):
        for action in [node("a", "http", method="GET", url="https://example.org"),
                       node("a", "email", to="demo@example.test", subject="Hi", body="Test"),
                       node("a", "ai", operation="summarize", input="Hi")]:
            self.assertIn("Confirm", self.step(action).data["error"])

    @override_settings(MAX_AI_CALLS=0, GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite")
    def test_ai_test_limits(self):
        action = node("a", "ai", operation="summarize", input="text")
        self.assertIn("call limit", self.step(action, confirm=True).data["error"])
        for _ in range(2):
            self.step(action, confirm=True)
        self.assertEqual(self.step(action, confirm=True).status_code, 429)

    def execute(self, nodes, edges, x=5):
        version = self.flow.versions.create(version_number=self.flow.versions.count() + 1,
                                            nodes=[self.start] + nodes, edges=edges)
        self.flow.active_version = version
        self.flow.is_active = True
        self.flow.save()
        queue_run(self.flow, "manual", {"x": x})
        run = claim_run("worker")
        execute_run(run)
        run.refresh_from_db()
        return run

    def branch(self, x, ref="{{start.x}}"):
        return self.execute([
            node("c", "condition", left="{{start.x}}", operator="equals", right=5),
            node("yes", mapping={"v": 1}), node("no", mapping={"v": 0}),
            node("s", "storage", collection="orders", data={"n": ref}),
        ], [edge("start", "c"), edge("c", "yes", "true"), edge("c", "no", "false"),
            edge("yes", "s"), edge("no", "s")], x)

    def test_join_both_ways(self):
        for n, selected, skipped in [(5, "yes", "no"), (6, "no", "yes")]:
            run = self.branch(n)
            state = run.execution_state
            self.assertEqual(run.status, "success")
            self.assertEqual(state["skipped_nodes"], [skipped])
            self.assertIn(selected, state["completed_nodes"])
            self.assertEqual(state["condition_results"]["c"]["result"], n == 5)
            self.assertEqual(run.records.get().data, {"n": n})
            self.assertEqual(run.step_runs.get(node_id="s").status, "success")
            self.assertEqual(run.output_data["record_id"], run.records.get().pk)
            self.assertEqual(len(state["inactive_edges"]), 2)

    def test_missing_skipped(self):
        run = self.branch(6, "{{yes.v}}")
        self.assertEqual(run.status, "failed")
        self.assertIn("skipped", run.error_message)
        self.assertFalse(run.records.exists())

    def test_records(self):
        run = self.branch(5)
        path = "/api/records/"
        detail = path + str(run.records.get().pk) + "/"
        self.assertEqual(self.client.get(detail).data["data"], {"n": 5})
        self.assertEqual(len(self.client.get(path + "?collection=orders").data), 1)
        self.assertEqual(self.client.get(path + "?collection=other").data, [])
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertEqual(self.client.get(path).data, [])

    @patch("engine.executor.email")
    @patch("engine.executor.http")
    @patch("engine.executor.ai")
    def test_nested_skipped_actions(self, ai, http, mail):
        nodes = [node("c", "condition", left=1, operator="equals", right=1),
                 node("end", mapping={"ok": True}),
                 node("d", "condition", left=1, operator="equals", right=1),
                 node("m", "email", to="a@example.test", subject="hi", body="hi"),
                 node("h", "http", method="GET", url="https://example.org"),
                 node("a", "ai", input="hi", operation="summarize"),
                 node("s", "storage", collection="contacts", data={})]
        edges = [edge("start", "c"), edge("c", "end", "true"), edge("c", "d", "false"),
                 edge("d", "m", "true"), edge("d", "h", "false"), edge("m", "a"), edge("h", "s")]
        run = self.execute(nodes, edges)
        self.assertEqual(run.status, "success")
        self.assertEqual(run.output_data, {"ok": True})
        self.assertEqual(run.step_runs.filter(status="skipped").count(), 5)
        self.assertFalse(run.records.exists())
        ai.assert_not_called()
        http.assert_not_called()
        mail.assert_not_called()

    def test_linear_types_and_storage(self):
        run = self.execute([node("t", mapping={"n": "{{start.x}}", "ok": True}),
                            node("s", "storage", collection="orders", data={"n": "{{t.n}}", "ok": "{{t.ok}}"})],
                           [edge("start", "t"), edge("t", "s")], 0)
        self.assertEqual(run.records.get().data, {"n": 0, "ok": True})
