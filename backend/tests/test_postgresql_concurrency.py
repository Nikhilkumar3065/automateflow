from datetime import timedelta
from queue import Queue
from threading import Barrier, Event, Thread
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import connection, connections, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from engine.executor import LostOwnership, claim_run, execute_run, update_owned
from engine.recovery import recover_one
from engine.scheduler import accept_due, sync_schedule
from engine.steps.actions import storage
from engine.steps.ai import ai, plan_request
from executions.models import Schedule, WebhookEvent, WorkflowRun
from executions.services import RunError, TemporaryError, queue_run
from workflows.models import Workflow
from .test_workflow_validation import edge, node, starter


@skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks and independent sessions.")
class PostgreSQLConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.owner = User.objects.create(username="owner")
        self.flow = Workflow.objects.create(owner=self.owner, name="Concurrent")
        self.save = node("save", "storage", collection="demo", data={"n": 1})

    def activate(self, kind="manual", action=None):
        config = {"trigger_type": kind}
        if kind == "manual":
            config["sample_data"] = {}
        if kind == "schedule":
            config["interval_seconds"] = 60
        action = action or self.save
        self.flow.active_version = self.flow.versions.create(
            version_number=1, nodes=[node("start", "trigger", **config), action],
            edges=[edge("start", action["id"])])
        self.flow.is_active = True
        self.flow.save()

    def race(self, operation):
        start = Barrier(2, timeout=15)
        results = Queue()

        def worker(index):
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET lock_timeout = '5s'")
                    cursor.execute("SET statement_timeout = '10s'")
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                start.wait()
                results.put((pid, operation(index)))
            except BaseException as exc:
                results.put(exc)
            finally:
                connections.close_all()

        threads = [Thread(target=worker, args=(i,), daemon=True) for i in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=35)
            self.assertFalse(thread.is_alive(), "Concurrent operation timed out")
        rows = [results.get_nowait() for _ in threads]
        for row in rows:
            if isinstance(row, BaseException):
                raise row
        self.assertNotEqual(rows[0][0], rows[1][0])
        return [result for pid, result in rows]

    def post(self, url, data):
        client = APIClient()
        client.force_authenticate(self.owner)
        return client.post(url, data, format="json")

    @override_settings(MAX_AI_CALLS=1, MAX_AI_COST=1)
    def test_copilot_reservations(self):
        from copilot.service import reserve

        def attempt(index):
            try:
                reserve(self.owner, 500)
                return True
            except RunError:
                return False

        self.assertCountEqual(self.race(attempt), [True, False])
        self.assertEqual(self.owner.copilotcall_set.count(), 1)

    def test_copilot_acceptance(self):
        from copilot.models import FixProposal

        self.activate(action=node("map", mapping={"text": "{{start.typo}}"}))
        run = WorkflowRun.objects.create(workflow=self.flow, version=self.flow.active_version,
                                         status="failed", failed_node="map",
                                         error_message="Missing data reference: {{start.typo}}")
        run.step_runs.create(node_id="start", status="success", output_data={"message": "hello"})
        proposal = FixProposal.objects.create(run=run, base=run.version, original="{{start.typo}}",
                                              replacement="{{start.message}}")
        responses = self.race(lambda i: self.post("/api/copilot/accept-fix/", {"proposal_id": proposal.pk}))
        self.assertCountEqual([r.status_code for r in responses], [201, 409])
        self.assertEqual(self.flow.versions.count(), 2)

    def test_versions(self):
        self.activate()
        original = self.flow.versions.values().get()
        url = f"/api/workflows/{self.flow.pk}/versions/"
        responses = self.race(lambda i: self.post(url, dict(starter(), change_summary=f"Edit {i}")))
        self.assertEqual([r.status_code for r in responses], [201, 201])
        versions = self.flow.versions.order_by("version_number")
        self.assertEqual(list(versions.values_list("version_number", flat=True)), [1, 2, 3])
        self.assertEqual(versions.values().first(), original)
        self.assertCountEqual(versions.values_list("change_summary", flat=True)[1:], ["Edit 0", "Edit 1"])

    def test_worker_claim(self):
        self.activate()
        run = queue_run(self.flow, "manual")
        both_returned = Barrier(2, timeout=10)

        @transaction.atomic
        def claim(i):
            row = claim_run(f"worker-{i}")
            # The winner still holds the row lock when the loser returns.
            both_returned.wait()
            return row

        winners = [row for row in self.race(claim) if row]
        self.assertEqual(len(winners), 1)
        run.refresh_from_db()
        self.assertEqual((run.pk, run.worker_id, run.status), (winners[0].pk, winners[0].worker_id, "running"))
        self.assertEqual(execute_run(winners[0]), "success")
        self.assertEqual(run.records.count(), 1)

    def test_webhook(self):
        self.activate("webhook")
        url = f"/api/webhooks/{self.flow.webhook_token}/"
        responses = self.race(lambda i: APIClient().post(
            url, {"n": 1}, format="json", HTTP_IDEMPOTENCY_KEY="same"))
        self.assertCountEqual([r.status_code for r in responses], [200, 202])
        run = WorkflowRun.objects.get()
        self.assertEqual(WebhookEvent.objects.get().run_id, run.pk)
        self.assertEqual([r.data["run_id"] for r in responses], [run.pk, run.pk])

    def test_concurrent_unkeyed_webhooks(self):
        self.activate("webhook")
        url = f"/api/webhooks/{self.flow.webhook_token}/"
        payloads = [{"n": 1, "nested": {"a": 2, "b": 3}},
                    {"nested": {"b": 3, "a": 2}, "n": 1}]
        responses = self.race(lambda i: APIClient().post(url, payloads[i], format="json"))
        self.assertCountEqual([r.status_code for r in responses], [200, 202])
        run = WorkflowRun.objects.get()
        self.assertEqual(WebhookEvent.objects.get().run_id, run.pk)
        self.assertTrue(all(r.data["run_id"] == run.pk for r in responses))

    def test_schedule(self):
        self.activate("schedule")
        sync_schedule(self.flow)
        due = Schedule.objects.get().next_run_at
        self.race(lambda i: accept_due(self.flow.pk, due))
        self.assertEqual(WorkflowRun.objects.get().scheduled_for, due)
        schedule = Schedule.objects.get()
        self.assertEqual(schedule.last_run_at, due)
        self.assertEqual(schedule.next_run_at, due + timedelta(seconds=60))

    def abandoned(self):
        self.activate(action=node("t", mapping={"n": 1}))
        queue_run(self.flow, "manual")
        old = claim_run("old")
        with patch("engine.executor.resolve", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            execute_run(old)
        WorkflowRun.objects.filter(pk=old.pk).update(lease_expires_at=timezone.now() - timedelta(seconds=1))
        return old

    def test_recovery(self):
        run = self.abandoned()
        self.assertCountEqual(self.race(lambda i: recover_one(run.pk)), ["queued", None])
        run.refresh_from_db()
        self.assertEqual(run.execution_state["recovery_count"], 1)
        self.assertEqual(run.execution_state["completed_nodes"], ["start"])
        self.assertEqual(execute_run(claim_run("replacement")), "success")
        self.assertEqual(run.step_runs.get(node_id="start").status, "success")
        self.assertEqual(list(run.step_runs.filter(node_id="t").order_by("attempt").values_list(
            "attempt", "status")), [(1, "interrupted"), (2, "success")])

    def test_manual_retry(self):
        self.activate(action=node("h", "http", method="GET", url="https://example.org"))
        run = queue_run(self.flow, "manual")
        with patch("engine.executor.http", side_effect=TemporaryError("HTTP 503")):
            for _ in range(3):
                WorkflowRun.objects.filter(pk=run.pk).update(next_attempt_at=timezone.now())
                execute_run(claim_run("worker"))
        url = f"/api/runs/{run.pk}/retry/"
        responses = self.race(lambda i: self.post(url, {}))
        self.assertCountEqual([r.status_code for r in responses], [202, 409])
        self.assertEqual(next(r.data["run_id"] for r in responses if r.status_code == 202), run.pk)
        saved = WorkflowRun.objects.get()
        self.assertEqual(saved.execution_state["manual_retry"], ["h", 3])
        self.assertEqual(saved.step_runs.count(), 4)
        with patch("engine.executor.http", return_value={"body": "ok"}) as send:
            self.assertEqual(execute_run(claim_run("next")), "success")
            send.assert_called_once()
        self.assertEqual(saved.step_runs.filter(node_id="h").count(), 4)

    def test_stale_worker(self):
        old = self.abandoned()
        transferred = Event()

        def compete(i):
            if i == 0:
                self.assertEqual(recover_one(old.pk), "queued")
                new = claim_run("new")
                transferred.set()
                return new
            self.assertTrue(transferred.wait(12))
            with self.assertRaises(LostOwnership):
                update_owned(old, execution_state={}, worker_id="", lease_expires_at=None)

        new = next(row for row in self.race(compete) if row)
        saved = WorkflowRun.objects.get()
        self.assertEqual(saved.worker_id, "new")
        self.assertEqual(saved.execution_state, new.execution_state)
        self.assertEqual(saved.lease_expires_at, new.lease_expires_at)

    @override_settings(GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("engine.steps.ai.generate", side_effect=TemporaryError("Provider unavailable"))
    def test_ai_reservation(self, generate):
        config = {"operation": "summarize", "input": "Hello"}
        self.activate(action=node("a", "ai", **config))
        for limit in ("calls", "cost"):
            run = queue_run(self.flow, "manual")
            owned = claim_run("worker")
            amount = plan_request(config, owned)[3]
            ready = Barrier(2, timeout=10)

            def reserve(i):
                snapshot = WorkflowRun.objects.get(pk=run.pk)
                ready.wait()
                with self.assertRaises(RunError) as error:
                    ai(config, snapshot)
                return str(error.exception)

            with override_settings(MAX_AI_CALLS=1 if limit == "calls" else 10,
                                   MAX_AI_COST=amount if limit == "cost" else 0.10):
                self.assertCountEqual(self.race(reserve), ["Provider unavailable", "Run ownership changed."])
                run.refresh_from_db()
                self.assertEqual((run.ai_calls, run.estimated_cost), (1, amount))
                with self.assertRaisesRegex(RunError, "call limit" if limit == "calls" else "cost"):
                    ai(config, run)
            generate.assert_called_once()
            generate.reset_mock()

    def test_storage(self):
        self.activate()
        for conflict in (False, True):
            run = queue_run(self.flow, "manual")

            def save(i):
                value = i if conflict else 1
                try:
                    result = storage({"collection": "demo", "data": {"n": value}}, run, "save", False)
                except RunError as exc:
                    self.assertIn("conflicts", str(exc))
                    return None
                return result["record_id"], value

            results = self.race(save)
            record = run.records.get()
            winner = (record.pk, record.data["n"])
            self.assertCountEqual(results, [winner, None if conflict else winner])
