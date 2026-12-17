from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth.models import User
from django.db import IntegrityError, OperationalError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from engine.executor import LostOwnership, claim_run, execute_run, update_owned
from engine.recovery import recover_expired
from engine.steps.http import http as send_http, retry_after
from executions.models import WebhookEvent, WorkflowRun
from executions.services import RunError, TemporaryError, queue_run
from workflows.models import Workflow
from .test_workflow_validation import edge, node


class ReliabilityTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create(username="owner")
        self.client.force_authenticate(self.user)
        self.flow = Workflow.objects.create(owner=self.user, name="Retry")
        self.start = node("start", "trigger", trigger_type="manual", sample_data={"n": 5})
        self.http = node("h", "http", method="GET", url="https://example.org")
        self.save = node("s", "storage", collection="demo", data={"n": "{{start.n}}"})
        self.mail = node("m", "email", to="a@example.test", subject="Hi", body="Hi")
        self.ai = node("a", "ai", operation="summarize", input="Hello")

    def activate(self, *actions, trigger=None, edges=None):
        nodes = [trigger or self.start, *actions]
        if edges is None:
            edges = [edge(a["id"], b["id"]) for a, b in zip(nodes, nodes[1:])]
        self.flow.active_version = self.flow.versions.create(
            nodes=nodes, edges=edges, version_number=self.flow.versions.count() + 1)
        self.flow.is_active = True
        self.flow.save()

    def queue(self, *actions, edges=None):
        self.activate(*actions, edges=edges)
        return queue_run(self.flow, "manual")

    def work(self, row):
        run = claim_run("worker")
        self.assertEqual(run.pk, row.pk)
        execute_run(run)
        row.refresh_from_db()

    def due(self, run):
        WorkflowRun.objects.filter(pk=run.pk).update(next_attempt_at=timezone.now())

    def expire(self, row):
        WorkflowRun.objects.filter(pk=row.pk).update(lease_expires_at=timezone.now() - timedelta(seconds=1))
        recover_expired()
        row.refresh_from_db()

    def interrupt(self, row, at):
        from engine.executor import process_node
        def crash(node, *args):
            if node["id"] == at:
                raise KeyboardInterrupt
            return process_node(node, *args)
        old = claim_run("original")
        with patch("engine.executor.process_node", side_effect=crash), self.assertRaises(KeyboardInterrupt):
            execute_run(old)
        row.refresh_from_db()
        return old

    @patch("engine.executor.http")
    def test_backoff_and_resume(self, http):
        http.side_effect = [TemporaryError("HTTP 503"), TemporaryError("HTTP 503"), {"body": "ok"}]
        r = self.queue(self.http, self.save)
        version = r.version_id
        for attempt in (1, 2):
            self.work(r)
            self.assertEqual((r.status, r.retry_count, r.worker_id, r.lease_expires_at),
                             ("retrying", attempt, "", None))
            step = r.step_runs.get(node_id="h", attempt=attempt)
            self.assertEqual(r.next_attempt_at - step.finished_at, timedelta(seconds=2**attempt))
            self.assertIsNone(claim_run("early"))
            self.assertEqual(self.client.get("/api/executions/dashboard/").data["failed_runs"], 0)
            info = self.client.get(f"/api/runs/{r.pk}/").data
            self.assertEqual(info["current_attempt"], attempt)
            self.assertEqual(info["next_attempt_at"], r.next_attempt_at)
            self.assertEqual(info["status"], "retrying")
            if attempt == 1:
                deadline, started = r.deadline_at, r.started_at
                other = self.queue()
                self.work(other)
                self.assertEqual(other.status, "success")
            self.due(r)
        self.work(r)
        self.assertEqual((r.status, r.version_id, r.deadline_at, r.started_at), ("success", version, deadline, started))
        self.assertEqual(r.step_runs.filter(node_id="start").count(), 1)
        self.assertEqual(r.records.count(), 1)
        steps = self.client.get(f"/api/runs/{r.pk}/").data["steps"]
        self.assertEqual([s["status"] for s in steps if s["node_id"] == "h"], ["failed","failed","success"])

    @patch("engine.executor.http", side_effect=TemporaryError("HTTP 503"))
    def test_exhaustion(self, http):
        r = self.queue(self.http, self.save)
        for _ in range(3):
            self.due(r)
            self.work(r)
        self.assertEqual((r.status, r.failed_node, http.call_count), ("failed", "h", 3))
        self.assertIn("exhausted", r.error_message)
        self.assertIn("503", r.error_message)
        self.assertFalse(r.records.exists())
        self.assertIsNotNone(r.finished_at)
        self.assertIsNone(claim_run("fourth"))

    @patch("engine.executor.http", side_effect=RunError("HTTP 503"))
    def test_no_text_matching(self, http):
        r = self.queue(self.http)
        self.work(r)
        self.assertEqual((r.status, r.retry_count), ("failed", 0))

    @patch("engine.steps.http.socket.getaddrinfo", return_value=[(0, 0, 0, "", ("8.8.8.8", 443))])
    @patch("requests.adapters.HTTPAdapter.send")
    def test_status_classification_and_stable_key(self, send, dns):
        self.queue(self.http)
        run = claim_run("worker")
        run.current_node = "h"
        config = dict(self.http["config"], headers={"Idempotency-Key": "generate"})
        response = send.return_value.__enter__.return_value
        response.headers = {"Retry-After": "7"}
        for code in (408, 429, 500, 502, 503, 504):
            response.status_code = code
            with self.assertRaises(TemporaryError) as error:
                send_http(config, run)
            self.assertEqual(error.exception.retry_after, 7)
            self.assertEqual(send.call_args.args[0].headers["Idempotency-Key"], f"{run.pk}-h")
        for code in (400, 401, 403, 404):
            response.status_code = code
            with self.assertRaises(RunError) as error:
                send_http(config, run)
            self.assertNotIsInstance(error.exception, TemporaryError)

    @patch("engine.executor.http", side_effect=TemporaryError("busy"))
    def test_missing_retry_deadline_cannot_reset_budget(self, http):
        r = self.queue(self.http)
        self.work(r)
        WorkflowRun.objects.update(deadline_at=None, next_attempt_at=timezone.now())
        self.assertIsNone(claim_run("replacement"))
        r.refresh_from_db()
        self.assertEqual(r.status, "failed")
        http.assert_called_once()

    @patch("engine.executor.http", side_effect=TemporaryError("timeout"))
    def test_unsafe_http(self, http):
        for method in ("POST", "PATCH", "PUT", "DELETE"):
            self.http["config"]["method"] = method
            r = self.queue(self.http)
            self.work(r)
            self.assertEqual(r.status, "failed")
            self.assertIn("duplicate", r.error_message)

    @patch("engine.executor.email", side_effect=TemporaryError("timeout"))
    def test_uncertain_email(self, mail):
        r = self.queue(self.mail)
        self.work(r)
        self.assertIn("resend blocked", r.error_message)
        mail.assert_called_once()

    @patch("engine.executor.http", side_effect=TemporaryError("HTTP 429", 10))
    def test_retry_after_and_deadline(self, http):
        self.assertEqual(retry_after("10"), 10)
        self.assertEqual(retry_after("bad"), 0)
        r = self.queue(self.http)
        self.work(r)
        self.assertEqual((r.next_attempt_at - r.step_runs.last().finished_at).total_seconds(), 10)
        self.due(r)
        WorkflowRun.objects.update(deadline_at=timezone.now() + timedelta(seconds=5))
        self.work(r)
        self.assertIn("deadline", r.error_message)
        self.assertEqual(r.status, "failed")

    @patch("engine.executor.storage", side_effect=OperationalError("private"))
    def test_storage_rollback(self, storage):
        r = self.queue(self.save)
        self.work(r)
        self.assertEqual(r.status, "retrying")
        self.assertNotIn("private", r.error_message)
        self.assertFalse(r.records.exists())

    @patch("engine.executor.email", return_value={"sent": True})
    @patch("engine.executor.http", side_effect=[TemporaryError("503"), {}])
    def test_preserve_branches_and_effects(self, http, mail):
        c = node("c", "condition", left=1, operator="equals", right=1)
        r = self.queue(c, self.mail, node("no", mapping={}), self.save, self.http,
                       edges=[edge("start","c"), edge("c","m","true"), edge("c","no","false"),
                              edge("m","s"), edge("no","s"), edge("s","h")])
        self.work(r)
        before = r.execution_state
        self.due(r)
        self.work(r)
        self.assertEqual(r.status, "success")
        self.assertEqual(r.execution_state["condition_results"], before["condition_results"])
        self.assertEqual(r.execution_state["skipped_nodes"], ["no"])
        self.assertEqual(r.records.count(), 1)
        mail.assert_called_once()

    @override_settings(GEMINI_API_KEY="test", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate")
    def test_ai_reservations(self, generate):
        generate.side_effect = [TemporaryError("busy"), SimpleNamespace(output_text='{"summary":"Hi"}', usage=None)]
        r = self.queue(self.ai)
        self.work(r)
        reserved = r.estimated_cost
        self.assertGreater(reserved, 0)
        self.due(r)
        self.work(r)
        self.assertEqual((r.status, r.ai_calls, r.estimated_cost), ("success", 2, reserved * 2))

    @override_settings(GEMINI_API_KEY="test", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate", side_effect=TemporaryError("busy"))
    def test_ai_retry_budget(self, generate):
        for limits in [{"MAX_AI_CALLS": 1}, {"MAX_AI_COST": 0.008}]:
            with override_settings(**limits):
                r = self.queue(self.ai)
                self.work(r)
                self.assertEqual((r.status, r.ai_calls), ("failed", 1))
                self.assertGreater(r.estimated_cost, 0)

    def test_valid_lease_and_terminal_ignored(self):
        r = self.queue()
        claim_run("owner")
        recover_expired()
        r.refresh_from_db()
        self.assertEqual(r.worker_id, "owner")
        execute_run(r)
        self.expire(r)
        self.assertEqual(r.status, "success")

    def test_missing_lease(self):
        r = self.queue()
        claim_run("owner")
        WorkflowRun.objects.update(lease_expires_at=None)
        recover_expired()
        r.refresh_from_db()
        self.assertEqual(r.status, "failed")

    def test_transform_recovery_and_fencing(self):
        r = self.queue(node("t", mapping={"n": "{{start.n}}"}), self.save)
        old = self.interrupt(r, "t")
        deadline = r.deadline_at
        self.expire(r)
        self.assertEqual(r.status, "queued")
        new = claim_run("new")
        with self.assertRaises(LostOwnership):
            update_owned(old, worker_id="", lease_expires_at=None)
        execute_run(new)
        execute_run(old)
        r.refresh_from_db()
        self.assertEqual((r.status, r.deadline_at), ("success", deadline))
        self.assertEqual(r.execution_state["outputs"]["t"], {"n": 5})
        self.assertEqual(r.step_runs.get(node_id="t",attempt=1).status, "interrupted")
        self.assertEqual(r.step_runs.get(node_id="t",attempt=2).status, "success")
        data = self.client.get(f"/api/runs/{r.pk}/").data
        self.assertEqual(data["recovery_count"], 1)
        self.assertEqual(data["interrupted_attempt"], 1)
        for value in ["acceptance", "worker_id", "execution_state", "lease_expires_at"]:
            self.assertNotIn(value, str(data))

    def test_interrupted_side_effects(self):
        self.http["config"]["method"] = "POST"
        for action in [self.http, self.mail]:
            r = self.queue(action)
            self.interrupt(r, action["id"])
            self.expire(r)
            self.assertEqual(r.status, "failed")
            self.assertIn("blocked", r.error_message)
            self.assertIsNone(claim_run("another"))

    @patch("engine.executor.http", return_value={"body": "ok"})
    def test_get_preserves_storage(self, http):
        r = self.queue(self.save, self.http)
        self.interrupt(r, "h")
        pk = r.records.get().pk
        self.expire(r)
        self.work(r)
        self.assertEqual(r.records.get().pk, pk)
        self.assertEqual(r.status, "success")
        self.assertEqual(r.step_runs.filter(node_id="s").count(), 1)

    def test_interrupted_limit(self):
        r = self.queue(self.http)
        for _ in range(3):
            self.interrupt(r, "h")
            self.expire(r)
        self.assertEqual(r.status, "failed")
        self.assertIn("exhausted", r.error_message)
        self.assertEqual(r.step_runs.filter(status="interrupted").count(), 3)

    def test_recovery_limit_before_start(self):
        r = self.queue()
        for _ in range(4):
            claim_run("crash")
            self.expire(r)
        self.assertEqual(r.status, "failed")
        self.assertIn("limit", r.error_message)

    def test_expired_deadline(self):
        r = self.queue(self.http)
        self.interrupt(r, "h")
        WorkflowRun.objects.update(deadline_at=timezone.now()-timedelta(seconds=1))
        self.expire(r)
        self.assertIn("deadline", r.error_message)
        self.assertEqual(r.status, "failed")

    def test_checkpoint_corruption(self):
        r = self.queue(self.http)
        self.interrupt(r, "h")
        r.execution_state["outputs"] = {}
        r.save(update_fields=["execution_state"])
        self.expire(r)
        self.assertEqual(r.status, "failed")
        self.assertIn("checkpoint", r.error_message)

    @patch("engine.executor.http", return_value={"body": "done"})
    def test_recover_join(self, http):
        decision = node("c", "condition", left=1, operator="equals", right=1)
        r = self.queue(decision, self.save, self.mail, self.http,
                       edges=[edge("start", "c"), edge("c", "s", "true"), edge("c", "m", "false"),
                              edge("s", "h"), edge("m", "h")])
        self.interrupt(r, "h")
        before = r.execution_state
        self.expire(r)
        self.work(r)
        self.assertEqual(r.status, "success")
        for key in ("condition_results", "active_edges", "inactive_edges", "skipped_nodes"):
            self.assertEqual(r.execution_state[key], before[key])
        self.assertEqual(r.step_runs.get(node_id="m").status, "skipped")
        self.assertEqual(r.records.count(), 1)

    def test_recover_storage_matching_or_conflicting(self):
        for value in (5, 7):
            r = self.queue(self.save)
            self.interrupt(r, "s")
            saved = r.records.create(workflow=self.flow, node_id="s", collection="demo", data={"n": value})
            self.expire(r)
            self.work(r)
            self.assertEqual(r.records.get().pk, saved.pk)
            self.assertEqual(r.status, "success" if value == 5 else "failed")

    @override_settings(GEMINI_API_KEY="test", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate", side_effect=KeyboardInterrupt)
    def test_interrupted_ai(self, generate):
        r = self.queue(self.ai)
        with self.assertRaises(KeyboardInterrupt):
            execute_run(claim_run("old"))
        self.expire(r)
        self.assertEqual((r.status, r.ai_calls), ("queued", 1))
        self.assertGreater(r.estimated_cost, Decimal(0))

    def hook(self, data, key="event-1"):
        headers = {} if key is None else {"HTTP_IDEMPOTENCY_KEY": key}
        return self.client.post(f"/api/webhooks/{self.flow.webhook_token}/", data, format="json", **headers)

    def webhook(self):
        self.activate(self.save, trigger=node("start", "trigger", trigger_type="webhook"))

    def test_unkeyed_duplicate_and_owner_isolation(self):
        self.webhook()
        first = self.hook({"n": 1, "other": False}, None)
        self.work(WorkflowRun.objects.get())
        duplicate = self.hook({"other": False, "n": 1}, None)
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(first.data["run_id"], duplicate.data["run_id"])
        self.assertEqual(self.flow.records.count(), 1)
        for key in ("distinct-1", "distinct-2"):
            self.assertEqual(self.hook({"n": 1, "other": False}, key).status_code, 202)
        self.flow = Workflow.objects.create(owner=User.objects.create(username="another"), name="Another")
        self.webhook()
        self.assertEqual(self.hook({"n": 1, "other": False}, None).status_code, 202)

    @override_settings(MAX_RUN_SECONDS=1)
    def test_initial_queue_delay_counts_against_deadline(self):
        run = self.queue(self.save)
        WorkflowRun.objects.filter(pk=run.pk).update(created_at=timezone.now() - timedelta(seconds=2))
        self.work(run)
        self.assertEqual(run.status, "failed")
        self.assertIn("deadline", run.error_message)
        self.assertFalse(run.records.exists())

    @patch("engine.executor.http", side_effect=TemporaryError("Unavailable", retry_after=30))
    def test_unrelated_work_during_backoff(self, http):
        waiting = self.queue(self.http)
        self.work(waiting)
        self.assertEqual(waiting.status, "retrying")
        other = self.queue(self.save)
        self.work(other)
        self.assertEqual(other.records.count(), 1)
        self.assertIsNone(claim_run("waiting"))

    def test_duplicate_and_conflict(self):
        self.webhook()
        first = self.hook({"n": 5, "x": 1})
        self.assertEqual((first.status_code, first.data["duplicate"]), (202, False))
        again = self.hook({"x": 1, "n": 5})
        self.assertEqual((again.status_code, again.data["duplicate"]), (200, True))
        self.assertEqual(first.data["run_id"], again.data["run_id"])
        self.assertEqual(self.hook({"n": 6}).status_code, 409)
        self.assertEqual(WebhookEvent.objects.count(), 1)
        r = WorkflowRun.objects.get()
        self.work(r)
        self.assertEqual(r.records.count(), 1)
        self.assertEqual(self.hook({"n": 5, "x": 1}).data["status"], "success")

    def test_original_state_and_version(self):
        self.webhook()
        self.hook({"n": 1})
        r = WorkflowRun.objects.get()
        WorkflowRun.objects.update(status="retrying", retry_count=1, ai_calls=2)
        self.activate()
        self.assertTrue(self.hook({"n": 1}).data["duplicate"])
        Workflow.objects.update(is_active=False)
        self.assertEqual(self.hook({"n": 1}).data["status"], "retrying")
        self.assertEqual(self.hook({}, "fresh").status_code, 404)
        row = WorkflowRun.objects.get()
        self.assertEqual((row.pk,row.version_id,row.ai_calls,row.retry_count), (r.pk,r.version_id,2,1))

    def test_keys_and_scope(self):
        self.webhook()
        for bad in ["", "a" * 129, "bad key"]:
            self.assertEqual(self.hook({}, bad).status_code, 400)
        self.hook({}, "one")
        self.flow = Workflow.objects.create(owner=self.user, name="second")
        self.webhook()
        self.assertEqual(self.hook({}, "one").status_code, 202)
        first = self.hook({}, None)
        self.assertEqual(first.status_code, 202)
        self.assertEqual(self.hook({}, None).data["run_id"], first.data["run_id"])
        self.assertEqual(WebhookEvent.objects.count(), 3)
        WebhookEvent.objects.filter(run_id=first.data["run_id"]).update(
            received_at=timezone.now() - timedelta(seconds=61))
        self.assertEqual(self.hook({}, None).status_code, 202)
        self.assertEqual(WebhookEvent.objects.count(), 4)

    def test_payload_id_and_header_priority(self):
        self.webhook()
        data = {"event_id": "payload"}
        self.hook(data, None)
        self.assertTrue(self.hook(data, None).data["duplicate"])
        self.assertFalse(self.hook(data, "header").data["duplicate"])

    @patch("executions.webhooks.WebhookEvent.objects.create", side_effect=IntegrityError())
    def test_event_rollback(self, insert):
        self.webhook()
        self.assertEqual(self.hook({}).status_code, 503)
        self.assertFalse(WorkflowRun.objects.exists())

    def exhaust(self, *actions):
        row = self.queue(*actions, self.http)
        with patch("engine.executor.http", side_effect=TemporaryError("Unavailable")):
            for _ in range(3):
                self.due(row)
                self.work(row)
        self.assertEqual(row.status, "failed")
        return row

    def retry(self, row):
        return self.client.post(f"/api/runs/{row.pk}/retry/")

    @override_settings(GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate")
    def test_manual_preserves_usage_history_pin_and_deadline(self, generate):
        generate.return_value = SimpleNamespace(output_text='{"summary":"ok"}', usage=SimpleNamespace(
            total_input_tokens=10, total_output_tokens=4, total_thought_tokens=1))
        row = self.exhaust(self.ai, self.save)
        before = row.version_id, row.deadline_at, row.ai_calls, row.estimated_cost, row.input_tokens, row.output_tokens
        self.activate()
        self.assertTrue(self.client.get(f"/api/runs/{row.pk}/").data["can_retry"])
        self.assertEqual(self.retry(row).status_code, 202)
        self.assertEqual(self.retry(row).status_code, 409)
        row.refresh_from_db()
        self.assertEqual((row.status, row.step_runs.count()), ("queued", 6))
        self.assertEqual(row.retry_count, 3)
        with patch("engine.executor.http", return_value={"ok": True}):
            self.work(row)
        self.assertEqual(row.status, "success")
        self.assertEqual(before, (row.version_id, row.deadline_at, row.ai_calls,
                                  row.estimated_cost, row.input_tokens, row.output_tokens))
        self.assertEqual(row.records.count(), 1)
        generate.assert_called_once()
        self.assertEqual(list(row.step_runs.filter(node_id="h").order_by("attempt").values_list(
            "status", flat=True)), ["failed"] * 3 + ["success"])

    def test_manual_owner(self):
        row = self.exhaust()
        self.client.force_authenticate(User.objects.create(username="other"))
        self.assertEqual(self.retry(row).status_code, 404)

    def test_manual_expired(self):
        row = self.exhaust()
        WorkflowRun.objects.update(deadline_at=timezone.now())
        self.assertIn("deadline", self.retry(row).data["detail"])

    def test_manual_invalid_checkpoint(self):
        row = self.exhaust()
        row.execution_state["outputs"] = {}
        row.save()
        self.assertEqual(self.retry(row).status_code, 409)

    def test_manual_unsafe_writes(self):
        for method in ("PUT", "DELETE", "PATCH", "POST"):
            self.http["config"]["method"] = method
            row = self.queue(self.http)
            with patch("engine.executor.http", side_effect=TemporaryError("timeout")):
                self.work(row)
            self.assertEqual(self.retry(row).status_code, 409)

    def test_manual_exhaustion_and_backoff(self):
        row = self.exhaust()
        self.assertEqual(self.retry(row).status_code, 202)
        with patch("engine.executor.http", side_effect=TemporaryError("timeout")):
            for attempt in range(4, 7):
                self.due(row)
                self.work(row)
                step = row.step_runs.get(node_id="h", attempt=attempt)
                if attempt < 6:
                    self.assertEqual(row.next_attempt_at-step.finished_at, timedelta(seconds=2**(attempt-3)))
        self.assertEqual(row.status, "failed")
        self.assertEqual(self.retry(row).status_code, 409)
        self.assertIsNone(claim_run("extra"))

    def test_manual_interruption_cannot_extend_cycle(self):
        row = self.exhaust()
        self.assertEqual(self.retry(row).status_code, 202)
        for _ in range(3):
            self.interrupt(row, "h")
            self.expire(row)
        self.assertEqual(row.status, "failed")
        self.assertEqual(row.step_runs.filter(node_id="h").count(), 6)
        self.assertEqual(self.retry(row).status_code, 409)

    @override_settings(FERNET_KEY=Fernet.generate_key().decode())
    def test_protected_condition_after_recovery(self):
        decision = node("c", "condition", left="{{start.access_token}}", operator="is_not_empty")
        self.activate(decision, self.save, self.mail, edges=[
            edge("start", "c"), edge("c", "s", "true"), edge("c", "m", "false")])
        row = queue_run(self.flow, "manual", {"access_token": "private-runtime", "n": 7})
        self.interrupt(row, "c")
        self.expire(row)
        self.work(row)
        self.assertEqual(row.status, "success")
        self.assertEqual(row.records.get().data, {"n": 7})
        visible = self.client.get(f"/api/runs/{row.pk}/").content.decode()
        self.assertNotIn(row.execution_state["protected_input"], visible)
        self.assertNotIn("private-runtime", visible + str(row.execution_state) + str(list(row.step_runs.values())))

    @override_settings(FERNET_KEY=Fernet.generate_key().decode())
    def test_wrong_runtime_key(self):
        self.activate(self.save)
        row = queue_run(self.flow, "manual", {"password": "private-runtime", "n": 3})
        with override_settings(FERNET_KEY=Fernet.generate_key().decode()):
            self.work(row)
        self.assertIn("encrypted", row.error_message)
        self.assertFalse(row.step_runs.exists())

    @override_settings(GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate")
    def test_preview_budget_across_cache_clear(self, generate):
        from django.core.cache import cache
        generate.return_value = SimpleNamespace(output_text='{"summary":"ok"}', usage=None)
        path = f"/api/workflows/{self.flow.pk}/test-step/"
        body = dict(nodes=[self.start, self.ai], edges=[edge("start", "a")], node_id="a", confirm=True)
        with override_settings(MAX_AI_COST=0.008):
            self.assertEqual(self.client.post(path, body, format="json").status_code, 200)
            cache.clear()
            self.assertIn("cost", self.client.post(path, body, format="json").data["error"])
        generate.assert_called_once()

    @override_settings(GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite", MAX_AI_OUTPUT_TOKENS=5)
    @patch("engine.steps.ai.generate")
    def test_thinking_limit(self, generate):
        generate.return_value = SimpleNamespace(output_text='{"summary":"ok"}', usage=SimpleNamespace(
            total_input_tokens=12, total_output_tokens=5, total_thought_tokens=1))
        row = self.queue(self.ai)
        self.work(row)
        self.assertEqual((row.status, row.output_tokens), ("failed", 6))
        self.assertIn("token limit", row.error_message)

    def test_nested_redaction_and_log_filter(self):
        from logging import LogRecord
        from engine.redactor import hide_webhook_path, redact
        hidden = "example-sensitive"
        data = {"nested": [{"encrypted_data": hidden}, "postgres://user:" + hidden + "@db",
                           "https://example.test/?api_key=" + hidden, "Basic " + hidden]}
        self.assertNotIn(hidden, str(redact(data)))
        record = LogRecord("django.server", 20, "", 0, "POST /api/webhooks/%s/", (hidden,), None)
        hide_webhook_path(record)
        self.assertNotIn(hidden, record.getMessage())

    def test_invalid_recovery_counter_blocks_resume(self):
        row = self.exhaust()
        self.assertEqual(self.retry(row).status_code, 202)
        row.refresh_from_db()
        row.execution_state["recovery_count"] = -1
        row.save()
        with patch("engine.executor.http") as send:
            self.work(row)
        send.assert_not_called()
        self.assertEqual(row.status, "failed")
        self.assertIn("checkpoint", row.error_message)

    def test_expired_queued_manual_retry(self):
        row = self.exhaust()
        self.assertEqual(self.retry(row).status_code, 202)
        WorkflowRun.objects.filter(pk=row.pk).update(deadline_at=timezone.now())
        self.work(row)
        self.assertEqual((row.status, row.worker_id, row.lease_expires_at), ("failed", "", None))
        self.assertIn("deadline", row.error_message)
        self.assertEqual(row.step_runs.filter(node_id="h").count(), 3)

    @override_settings(GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate")
    def test_partial_usage_above_reservation(self, generate):
        generate.return_value = SimpleNamespace(output_text='{"summary":"ok"}',
                                                usage=SimpleNamespace(total_input_tokens=400000))
        row = self.queue(self.ai)
        self.work(row)
        self.assertEqual(row.estimated_cost, Decimal("0.12"))
        self.assertIn("cost", row.error_message)

    @override_settings(GEMINI_API_KEY="synthetic/key+value")
    def test_encoded_and_inline_secrets(self):
        from engine.redactor import redact
        for text in ("Cookie: synthetic", "signature=synthetic", "Basic%20synthetic",
                     "auth%3Dsynthetic", "synthetic%2Fkey%2Bvalue"):
            self.assertNotIn("synthetic", redact(text))
