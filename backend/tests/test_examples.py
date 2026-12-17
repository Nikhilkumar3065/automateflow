import json
from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.utils import timezone

from engine.executor import claim_run, execute_run
from executions.services import queue_run
from workflows.models import Workflow


@override_settings(GEMINI_API_KEY="mock-only", GEMINI_MODEL="gemini-3.5-flash-lite",
                   RELIABILITY_DEMO=True, EMAIL_HOST="127.0.0.1", EMAIL_PORT=1025)
class ExampleTests(TestCase):
    """Execute exported JSON with deterministic provider fixtures and no network."""

    def setUp(self):
        self.user = User.objects.create(username="examples")

    def execute(self, name, kind="manual", **kwargs):
        graph = json.loads((settings.ROOT_DIR / "examples" / (name + ".json")).read_text())
        flow = Workflow.objects.create(owner=self.user, name=name)
        flow.active_version = flow.versions.create(version_number=1, **graph)
        flow.is_active = True
        flow.save()
        run = queue_run(flow, kind, **kwargs)
        execute_run(claim_run("examples"))
        run.refresh_from_db()
        self.assertEqual(run.status, "success", run.error_message)
        return run

    @patch("engine.steps.actions.send_mail", return_value=1)
    @patch("engine.steps.ai.generate")
    def test_contact(self, generate, send):
        for category, message in [("sales", "Can I buy this?"), ("support", "I need help signing in.")]:
            generate.return_value = SimpleNamespace(output_text=json.dumps({"category": category}))
            run = self.execute("contact_classifier", "webhook", data={"message": message})
            if category == "sales":
                self.assertFalse(run.records.exists())
            else:
                self.assertEqual(run.records.get().data, {"category": category, "message": message})
        send.assert_called_once()

    @patch("engine.steps.ai.generate")
    def test_draft(self, generate):
        generate.side_effect = [SimpleNamespace(output_text=json.dumps(value)) for value in [
            {"customer_name": "Demo", "email": "demo@example.test", "phone": None},
            {"summary": "Brochure request"}, {"text": "Which model?"}]]
        record = self.execute("customer_email").records.get()
        self.assertEqual(record.collection, "drafts")
        self.assertEqual(record.data["reply"], "Which model?")

    @patch("engine.executor.http")
    def test_schedule(self, http):
        http.return_value = {"status_code": 200, "body": {"title": "Task", "completed": False}}
        run = self.execute("scheduled_api", "schedule", scheduled_for=timezone.now(), data={})
        self.assertEqual(run.records.get().data, {"title": "Task", "done": False})

    def test_export(self):
        self.assertEqual(self.execute("copilot_workflow").records.get().data, {"message": "Hello"})
