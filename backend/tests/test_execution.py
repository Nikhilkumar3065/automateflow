import io
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITransactionTestCase

from engine.executor import claim_run, execute_run
from engine.scheduler import queue_due_schedules
from executions.models import Schedule, WorkflowRun
from workflows.models import Workflow
from .test_workflow_validation import node, edge


# run_worker closes its connections. Let it reconnect outside a test-wide transaction.
class ExecutionTests(APITransactionTestCase):
    def setUp(self):
        self.owner = User.objects.create(username="owner")
        self.other = User.objects.create(username="other")
        self.client.force_authenticate(self.owner)
        self.flow = Workflow.objects.create(owner=self.owner, name="Manual Trigger Demo")
        self.base = f"/api/workflows/{self.flow.pk}/"
        self.hook = f"/api/webhooks/{self.flow.webhook_token}/"
        self.first = self.version()
        self.activate(self.first)

    def version(self, kind="manual", sample="first", interval=60, action=False):
        config = {"trigger_type": kind}
        if kind == "manual":
            config["sample_data"] = {"message": sample}
        if kind == "schedule":
            config["interval_seconds"] = interval
        nodes = [node("start", "trigger", **config)]
        edges = []
        if action:
            # Exercise a real, deterministic HTTP rejection without external traffic.
            nodes.insert(0, node("http", "http", method="GET", url="http://127.0.0.1/"))
            edges.append(edge("start", "http"))
        return self.flow.versions.create(version_number=self.flow.versions.count() + 1,
                                         nodes=nodes, edges=edges)

    def activate(self, version):
        result = self.client.post(self.base + "activate/", {"version_id": version.pk}, format="json")
        self.assertEqual(result.status_code, 200, result.data)

    def manual(self, data=None, status=202):
        response = self.client.post(self.base + "run/", {} if data is None else data, format="json")
        self.assertEqual(response.status_code, status)
        if status == 202:
            return WorkflowRun.objects.get(pk=response.data["run_id"])

    def work(self):
        run = claim_run("test-worker")
        self.assertIsNotNone(run)
        execute_run(run)
        run.refresh_from_db()
        return run

    def test_manual_queued_only(self):
        run = self.manual()
        self.assertEqual((run.status, run.version, run.trigger_type), ("queued", self.first, "manual"))
        self.assertFalse(run.step_runs.exists())
        self.assertEqual(run.input_data, {"message": "first"})
        self.assertIsNone(run.started_at)

    def test_manual_custom_and_empty(self):
        for value in ({"custom": [1, 2]}, {}):
            self.assertEqual(self.manual({"input_data": value}).input_data, value)

    def test_bad_input(self):
        for data in ({"input_data": None}, {"input_data": []}, {"status": "success"},
                     {"version_id": 1}, {"input_data": {"x": "z" * 270000}}):
            self.manual(data, 400)
        self.assertFalse(WorkflowRun.objects.exists())

    def test_manual_ownership(self):
        self.client.force_authenticate(None)
        self.manual(status=401)
        self.client.force_authenticate(self.other)
        self.manual(status=404)

    def test_manual_inactive_or_missing(self):
        Workflow.objects.update(is_active=False)
        self.manual(status=400)
        Workflow.objects.update(is_active=True, active_version=None)
        self.manual(status=400)

    def test_manual_wrong_trigger(self):
        self.activate(self.version("webhook"))
        self.manual(status=400)

    def test_success_checkpoint_and_timing(self):
        self.manual()
        run = self.work()
        self.assertEqual(run.status, "success")
        self.assertEqual(run.output_data, {"message": "first"})
        self.assertEqual(run.execution_state["outputs"]["start"], run.output_data)
        self.assertEqual(run.execution_state["completed_nodes"], ["start"])
        self.assertEqual(run.execution_state["pending_nodes"], [])
        self.assertEqual(run.executed_steps, 1)
        step = run.step_runs.get()
        self.assertEqual(step.output_data, run.output_data)
        self.assertEqual((step.attempt, step.status), (1, "success"))
        self.assertLessEqual(run.started_at, step.started_at)
        self.assertLessEqual(step.finished_at, run.finished_at)
        self.assertGreaterEqual(step.duration_ms, 0)
        self.assertFalse(run.worker_id)
        self.assertIsNone(run.lease_expires_at)
        self.assertIsNone(claim_run("another"))

    def test_version_pin(self):
        old = self.manual()
        new = self.version(sample="second")
        self.activate(new)
        self.manual()
        result = self.work()
        self.assertEqual((result.pk, result.version, result.output_data["message"]), (old.pk, self.first, "first"))
        self.assertEqual(self.work().output_data["message"], "second")

    def test_deactivate_after_acceptance(self):
        self.manual()
        self.client.post(self.base + "deactivate/")
        self.assertEqual(self.work().status, "success")

    def test_unaccepted_run(self):
        WorkflowRun.objects.create(workflow=self.flow, version=self.first, trigger_type="manual")
        self.assertEqual(self.work().status, "failed")

    def test_invalid_version(self):
        self.manual()
        self.flow.versions.update(nodes=[])
        run = self.work()
        self.assertEqual(run.status, "failed")
        self.assertFalse(run.step_runs.exists())

    def test_version_mismatch(self):
        run = self.manual()
        other = Workflow.objects.create(owner=self.other, name="other")
        WorkflowRun.objects.filter(pk=run.pk).update(workflow=other)
        self.assertIn("belong", self.work().error_message)

    def test_action_failure_preserves_trigger_and_order(self):
        self.activate(self.version(action=True))
        self.manual()
        run = self.work()
        self.assertEqual((run.status, run.failed_node), ("failed", "http"))
        trigger, action = run.step_runs.all()
        self.assertEqual((trigger.status, action.status), ("success", "failed"))
        self.assertEqual(trigger.output_data, {"message": "first"})
        self.assertIn("not allowed", action.error_message)
        self.assertEqual(run.executed_steps, 1)
        self.assertFalse(run.worker_id)

    def test_condition_stops_before_branches(self):
        version = self.version()
        version.nodes.extend([node("c", "condition", operator="equals", left=1, right=1),
                              node("yes", mapping={}), node("no", mapping={})])
        version.edges = [edge("start", "c"), edge("c", "yes", "true"), edge("c", "no", "false")]
        version.save()
        self.activate(version)
        self.manual()
        run = self.work()
        self.assertEqual(run.status, "success")
        self.assertEqual(run.step_runs.get(node_id="yes").status, "success")
        self.assertEqual(run.step_runs.get(node_id="no").status, "skipped")

    def test_existing_deadline(self):
        self.manual()
        WorkflowRun.objects.update(deadline_at=timezone.now() - timedelta(seconds=1))
        self.assertIn("deadline", self.work().error_message)

    def test_deadline_after_node(self):
        self.manual()
        run = claim_run("test-worker")

        def expire(node, data):
            run.deadline_at = timezone.now() - timedelta(seconds=1)
            return data

        with patch("engine.executor.process_node", side_effect=expire):
            execute_run(run)
        run.refresh_from_db()
        self.assertEqual(run.status, "failed")
        self.assertIn("deadline", run.step_runs.get().error_message)
        self.assertEqual(run.step_runs.get().finished_at, run.finished_at)

    def test_unexpected_exception_safe(self):
        self.manual()
        with patch("engine.executor.process_node", side_effect=RuntimeError("private")):
            run = self.work()
        self.assertEqual(run.status, "failed")
        self.assertNotIn("private", run.error_message)
        self.assertEqual(run.step_runs.get().status, "failed")

    def test_claim_and_lost_ownership(self):
        self.manual()
        run = claim_run("first")
        self.assertEqual((run.status, run.worker_id), ("running", "first"))
        self.assertGreater(run.lease_expires_at, timezone.now())
        self.assertIsNotNone(run.deadline_at)
        self.assertIsNone(claim_run("second"))
        WorkflowRun.objects.update(worker_id="second")
        execute_run(run)
        self.assertFalse(run.step_runs.exists())
        run.refresh_from_db()
        self.assertEqual(run.status, "running")

    def test_future_run(self):
        self.manual()
        WorkflowRun.objects.update(next_attempt_at=timezone.now() + timedelta(days=1))
        self.assertIsNone(claim_run("worker"))

    def test_once_and_next_worker(self):
        self.activate(self.version(action=True))
        first = self.manual()
        self.activate(self.first)
        second = self.manual()
        for expected in ["queued", "success"]:
            call_command("run_worker", once=True, stdout=io.StringIO())
            first.refresh_from_db()
            second.refresh_from_db()
            self.assertEqual(first.status, "failed")
            self.assertEqual(second.status, expected)

    def test_webhook_success(self):
        self.activate(self.version("webhook"))
        self.client.force_authenticate(None)
        input_data = {"customer": {"name": "Demo"}}
        result = self.client.post(self.hook, input_data, format="json")
        self.assertEqual(result.status_code, 202)
        self.assertEqual(result.data["status"], "queued")
        self.assertEqual(self.work().output_data, input_data)

    def test_webhook_wrong_token_and_type(self):
        self.assertEqual(self.client.post(f"/api/webhooks/{uuid.uuid4()}/", {}, format="json").status_code, 404)
        self.assertEqual(self.client.post(self.hook, {}, format="json").status_code, 400)
        self.activate(self.version("webhook"))
        self.client.post(self.base + "deactivate/")
        self.assertEqual(self.client.post(self.hook, {}, format="json").status_code, 404)

    def test_webhook_bad_body(self):
        self.activate(self.version("webhook"))
        for body in ["{", "[]", "", '{"data":"' + "a" * 270000 + '"}']:
            self.assertEqual(self.client.post(self.hook, body, content_type="application/json").status_code, 400)
        self.assertFalse(WorkflowRun.objects.exists())

    def test_webhook_url_private(self):
        self.activate(self.version("webhook"))
        url = self.base + "webhook-url/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["url"].endswith(self.hook))
        self.assertIn("no-store", response["Cache-Control"])
        self.assertNotIn(str(self.flow.webhook_token), str(self.client.get(self.base).data))
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(url).status_code, 401)

    def test_webhook_logs_hide_path(self):
        import logging
        for name in ["django.request", "django.server"]:
            with self.assertLogs(name, level="WARNING") as captured:
                logging.getLogger(name).warning("POST %s", self.hook)
            self.assertNotIn(str(self.flow.webhook_token), str(captured.output))

    def test_redaction_nested(self):
        self.activate(self.version("webhook"))
        body = {"data": [{"access_token": "private", "client_secret": "private",
                          "password": "private", "api_key": "private", "Authorization": "private"}],
                "message": self.hook}
        self.client.post(self.hook, body, format="json")
        run = self.work()
        history = self.client.get(f"/api/runs/{run.pk}/").data
        for value in (run.input_data, run.execution_state, history):
            self.assertNotIn("private", str(value))
            self.assertNotIn(str(self.flow.webhook_token), str(value))
            self.assertIn("[REDACTED]", str(value))

    def test_schedule_activation_and_draft(self):
        self.activate(self.version("schedule", interval=30))
        row = Schedule.objects.get()
        self.assertTrue(row.is_enabled)
        self.assertEqual(row.interval_seconds, 30)
        new = self.version("schedule", interval=90)
        self.assertEqual(Schedule.objects.get().next_run_at, row.next_run_at)
        self.activate(new)
        self.assertEqual(Schedule.objects.get().interval_seconds, 90)
        self.assertEqual(self.client.get(self.base + "schedule/").data["interval_seconds"], 90)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.base + "schedule/").status_code, 404)

    def test_due_and_missed_intervals(self):
        version = self.version("schedule", interval=10)
        self.activate(version)
        due = Schedule.objects.get().next_run_at
        queue_due_schedules(due - timedelta(seconds=1))
        self.assertFalse(WorkflowRun.objects.exists())
        now = due + timedelta(seconds=305)
        queue_due_schedules(now)
        queue_due_schedules(now)
        row = Schedule.objects.get()
        self.assertEqual(row.last_run_at, due)
        self.assertEqual(row.next_run_at, due + timedelta(seconds=310))
        run = WorkflowRun.objects.get()
        self.assertEqual((run.status, run.version, run.scheduled_for), ("queued", version, due))
        self.assertEqual(self.work().output_data["scheduled_for"], due.isoformat())

    def test_deactivated_schedule(self):
        self.activate(self.version("schedule"))
        self.client.post(self.base + "deactivate/")
        self.assertFalse(Schedule.objects.get().is_enabled)
        queue_due_schedules(timezone.now() + timedelta(days=1))
        self.assertFalse(WorkflowRun.objects.exists())

    def test_repeated_occurrence_and_once(self):
        self.activate(self.version("schedule"))
        due = timezone.now() - timedelta(seconds=2)
        Schedule.objects.update(next_run_at=due)
        call_command("run_worker", once=True, stdout=io.StringIO())
        self.assertEqual(WorkflowRun.objects.get().status, "success")
        Schedule.objects.update(next_run_at=due)
        queue_due_schedules()
        self.assertEqual(WorkflowRun.objects.count(), 1)
        self.assertGreater(Schedule.objects.get().next_run_at, timezone.now())

    def test_schedule_switch(self):
        for kind in ("manual", "webhook"):
            self.activate(self.version("schedule"))
            self.activate(self.version(kind))
            self.assertFalse(Schedule.objects.get().is_enabled)

    def test_disabled_schedule(self):
        self.activate(self.version("schedule"))
        Schedule.objects.update(is_enabled=False)
        queue_due_schedules(timezone.now() + timedelta(days=1))
        self.assertFalse(WorkflowRun.objects.exists())

    def test_history_ownership(self):
        row = self.manual()
        path = f"/api/runs/{row.pk}/"
        self.assertEqual(len(self.client.get("/api/runs/").data), 1)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/runs/").data, [])
        self.assertEqual(self.client.get(path).status_code, 404)
        self.client.force_authenticate(None)
        for url in [path, "/api/runs/"]:
            self.assertEqual(self.client.get(url).status_code, 401)

    def test_history_details_and_dashboard(self):
        self.activate(self.version(action=True))
        row = self.manual()
        dashboard = "/api/executions/dashboard/"
        self.assertEqual(self.client.get(dashboard).data["recent_runs"][0]["status"], "queued")
        self.work()
        result = self.client.get(f"/api/runs/{row.pk}/").data
        self.assertEqual(result["version_number"], 2)
        self.assertEqual(len(result["steps"]), 2)
        self.assertIn("not allowed", result["error_message"])
        for key in ["execution_state", "worker_id", "lease_expires_at", "webhook_token"]:
            self.assertNotIn(key, result)
        self.activate(self.first)
        self.manual()
        self.work()
        data = self.client.get(dashboard).data
        self.assertEqual((data["successful_runs"], data["failed_runs"]), (1, 1))
