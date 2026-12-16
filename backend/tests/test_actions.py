from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import requests
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.utils import timezone
from httpx2 import TimeoutException

from credentials.models import Credential
from engine.data_mapper import resolve
from engine.steps.actions import condition, email, storage
from engine.steps.ai import ai
from engine.steps.http import http
from executions.models import WorkflowRun
from executions.services import RunError
from workflows.models import Workflow


class MappingTests(TestCase):
    def test_nested_and_types(self):
        source = {"start": {"items": [{"name": "Demo"}], "a": False, "b": 0, "c": None,
                            "d": [], "e": {}, "f": "", "g": 123}}
        mapping = {"x": ["{{start.items.0.name}}", "{{start.a}}", "{{start.b}}",
                         "{{start.c}}", "{{start.d}}", "{{start.e}}", "{{start.f}}", "{{start.g}}"]}
        result = resolve(mapping, source)
        self.assertEqual(result["x"], ["Demo", False, 0, None, [], {}, "", 123])
        self.assertIs(result["x"][1], False)
        self.assertIs(type(result["x"][2]), int)
        self.assertEqual(mapping["x"][0], "{{start.items.0.name}}")

    def test_interpolation(self):
        self.assertEqual(resolve("Hi {{n.name}} {{n.x}}", {"n": {"name": "Jo", "x": 0}}), "Hi Jo 0")

    def test_untrusted(self):
        self.assertEqual(resolve("{{a.x}}", {"a": {"x": "{{b.secret}}"}}), "{{b.secret}}")

    def test_invalid(self):
        for value in ["{{a}}", "{{a.x}", "{{b.no}}", "{{a.missing}}", "Hi {{a.list}}"]:
            with self.subTest(value=value), self.assertRaises(RunError):
                resolve(value, {"a": {"list": []}})

    def test_unavailable(self):
        with self.assertRaisesRegex(RunError, "skipped"):
            resolve("{{a.x}}", {}, ["a"])
        with self.assertRaisesRegex(RunError, "Sensitive"):
            resolve("{{a.x}}", {"a": {"x": "[REDACTED]"}})

    def test_expansion_limit(self):
        with self.assertRaisesRegex(RunError, "256"):
            resolve(["{{a.x}}"] * 3, {"a": {"x": "x" * 100000}})

    def test_comparisons(self):
        for op, left, right, expected in [
            ("equals", True, True, True), ("not_equals", False, True, True),
            ("greater_than", 2, 1, True), ("less_than", "a", "b", True),
            ("greater_than_or_equal", 2, 2, True), ("less_than_or_equal", 2, 1, False),
            ("contains", ["a"], "a", True), ("contains", "sales", "ale", True),
            ("not_contains", "abc", "b", False), ("is_empty", None, None, True),
            ("is_empty", [], None, True), ("is_empty", 0, None, False),
            ("is_not_empty", False, None, True),
        ]:
            self.assertEqual(condition(dict(left=left, operator=op, right=right)),
                             {"result": expected, "branch": str(expected).lower()})

    def test_bad_comparison(self):
        for op in ["bad", "greater_than", "equals", "contains"]:
            with self.assertRaises(RunError):
                condition(dict(left=1, operator=op, right="1"))


class HandlerTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create(username="tester")
        flow = Workflow.objects.create(owner=self.owner, name="test")
        self.run = WorkflowRun.objects.create(workflow=flow, version=flow.versions.create(version_number=1),
                                              trigger_type="manual", status="running", worker_id="worker",
                                              deadline_at=timezone.now() + timedelta(seconds=60))
        self.config = {"method": "POST", "url": "https://example.org/demo", "body": {"value": 2}}
        self.mail = {"to": "demo@example.test", "subject": "Hello", "body": "Hello Demo"}
        self.storage = {"collection": "demo", "data": {"n": 2}}
        dns = patch("engine.steps.http.socket.getaddrinfo", return_value=[(0, 0, 0, "", ("8.8.8.8", 443))])
        self.dns = dns.start()
        self.addCleanup(dns.stop)
        transport = patch("requests.adapters.HTTPAdapter.send")
        self.send = transport.start()
        self.addCleanup(transport.stop)
        self.response = self.send.return_value.__enter__.return_value
        self.response.headers = {}
        self.response.status_code = 200
        self.response.iter_content.return_value = [b'{"n":2}']

    def test_http_json_and_body(self):
        self.assertEqual(http(self.config, self.run), {"status_code": 200, "body": {"n": 2}})
        request = self.send.call_args.args[0]
        self.assertIn(b'"value"', request.body)
        self.assertIn("8.8.8.8", request.url)
        self.assertEqual(request.headers["Host"], "example.org")

    @override_settings(MAX_HTTP_TIMEOUT=3)
    def test_http_timeout_uses_smaller_of_limit_and_time_left(self):
        for remaining, maximum in [(20, 3), (1, 1)]:
            self.run.deadline_at = timezone.now() + timedelta(seconds=remaining)
            http(dict(self.config, timeout=10), self.run)
            timeout = self.send.call_args.kwargs["timeout"]
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, maximum)

    def test_text_and_empty(self):
        for body, expected in [(b"text", "text"), (b"", None)]:
            self.response.iter_content.return_value = [body]
            self.assertEqual(http(self.config, self.run)["body"], expected)

    def test_errors(self):
        for exc in [requests.Timeout(), requests.ConnectionError()]:
            self.send.side_effect = exc
            with self.assertRaises(RunError):
                http(self.config, self.run)

    def test_redirect_and_failure(self):
        for status in (301, 400, 503):
            self.response.status_code = status
            with self.assertRaisesRegex(RunError, str(status)):
                http(self.config, self.run)
        self.assertEqual(self.send.call_count, 3)

    def test_size(self):
        self.response.iter_content.return_value = [b"a" * 262145]
        with self.assertRaisesRegex(RunError, "256"):
            http(self.config, self.run)

    def test_private_and_unsafe(self):
        for ip in ["127.0.0.1", "10.1.2.3", "169.254.169.254", "::1", "192.168.1.2"]:
            self.dns.return_value = [(0, 0, 0, "", (ip, 80))]
            with self.assertRaises(RunError):
                http(self.config, self.run)
        for url in ["file:///x", "http://a:b@host/"]:
            with self.assertRaises(RunError):
                http(dict(self.config, url=url), self.run)
        self.send.assert_not_called()

    def test_deadline(self):
        self.run.deadline_at = timezone.now() - timedelta(seconds=1)
        with self.assertRaisesRegex(RunError, "deadline"):
            http(self.config, self.run)
        self.send.assert_not_called()

    def test_deadline_during_stream(self):
        def stream(size):
            self.run.deadline_at = timezone.now() - timedelta(seconds=1)
            yield b"late"
        self.response.iter_content.side_effect = stream
        with self.assertRaisesRegex(RunError, "deadline"):
            http(self.config, self.run)

    def test_credentials(self):
        for kind, secret, header in [
            ("api_key", {"api_key": "sample-private"}, "X-API-Key"),
            ("bearer_token", {"token": "sample-private"}, "Authorization"),
            ("basic_auth", {"username": "tester", "password": "sample-private"}, "Authorization"),
        ]:
            item = Credential(owner=self.owner, name=kind, credential_type=kind)
            item.set_secret(secret)
            item.save()
            self.response.iter_content.return_value = [b'{"echo":"sample-private"}']
            output = http(dict(self.config, credential_id=item.pk), self.run)
            self.assertNotIn("sample-private", str(output))
            self.assertIn(header, self.send.call_args.args[0].headers)
            item.owner = User.objects.create(username=kind)
            item.save()
            with self.assertRaisesRegex(RunError, "credential"):
                http(dict(self.config, credential_id=item.pk), self.run)

    @patch("engine.steps.actions.send_mail", return_value=1)
    def test_mail(self, send):
        config = resolve(dict(self.mail, body="Hello {{start.name}}"), {"start": {"name": "Demo"}})
        self.assertTrue(email(config, self.run)["sent"])
        self.assertEqual(send.call_args.args[:2], ("Hello", "Hello Demo"))
        self.assertEqual(send.call_args.args[3], ["demo@example.test"])

    @patch("engine.steps.actions.send_mail")
    def test_mail_rejection(self, send):
        for change in [{"to": "bad"}, {"subject": "x\nBcc:x"}, {"to": "x\ry"}]:
            with self.assertRaises(RunError):
                email({**self.mail, **change}, self.run)
        with override_settings(EMAIL_HOST="example.org"), self.assertRaises(RunError):
            email(self.mail, self.run)
        send.assert_not_called()

    @patch("engine.steps.actions.send_mail", return_value=0)
    def test_mail_failure(self, send):
        with self.assertRaises(RunError):
            email(self.mail, self.run)
        send.side_effect = OSError()
        with self.assertRaises(RunError):
            email(self.mail, self.run)

    def test_storage(self):
        a = storage(self.storage, self.run, "save", False)
        self.assertEqual(storage(self.storage, self.run, "save", False), a)
        record = self.run.records.get()
        self.assertEqual((record.workflow, record.node_id, record.data), (self.run.workflow, "save", {"n": 2}))
        with self.assertRaises(RunError):
            storage(dict(self.storage, data={"n": 3}), self.run, "save", False)

    def test_preview(self):
        self.assertFalse(storage(self.storage, self.run, "save", True)["saved"])
        self.assertFalse(self.run.records.exists())


@override_settings(GEMINI_API_KEY="dummy", GEMINI_MODEL="gemini-3.5-flash-lite")
class AITests(TestCase):
    def setUp(self):
        self.run = WorkflowRun(deadline_at=timezone.now() + timedelta(seconds=30))
        self.config = dict(operation="classify", input="Hello", categories=["sales", "support", "spam"])
        provider = patch("engine.steps.ai.generate")
        self.generate = provider.start()
        self.addCleanup(provider.stop)
        self.generate.return_value = SimpleNamespace(output_text='{"category":"sales"}',
            usage=SimpleNamespace(total_input_tokens=12, total_output_tokens=5, total_thought_tokens=2))

    def test_classification_and_usage(self):
        self.assertEqual(ai(self.config, self.run)["category"], "sales")
        self.assertEqual((self.run.ai_calls, self.run.input_tokens, self.run.output_tokens), (1, 12, 7))
        self.assertGreater(self.run.estimated_cost, 0)

    def test_operations(self):
        for operation, value in [("extract", '{"customer":null}'), ("summarize", '{"summary":"Hi"}'),
                                 ("write", '{"text":"Hi"}')]:
            self.generate.return_value.output_text = value
            self.assertTrue(ai(dict(operation=operation, input="Hi", fields=["customer"]), self.run))

    def test_invalid_responses(self):
        for text in ["", "bad", '{"category":"wrong"}', '{"category":2}', '{"category":"sales","extra":1}']:
            self.generate.return_value.output_text = text
            self.run.ai_calls = 0
            with self.assertRaises(RunError):
                ai(self.config, self.run)

    def test_missing_extraction(self):
        with self.assertRaises(RunError):
            ai(dict(operation="extract", input="Hi", fields=["customer"]), self.run)

    def test_limits(self):
        for setting in ["MAX_AI_CALLS", "MAX_AI_OUTPUT_TOKENS", "MAX_AI_COST"]:
            with override_settings(**{setting: 0}), self.assertRaises(RunError):
                ai(self.config, self.run)
        self.generate.assert_not_called()

    def test_failed_attempt_reserved(self):
        self.generate.side_effect = RunError("provider unavailable")
        with self.assertRaises(RunError):
            ai(self.config, self.run)
        self.assertEqual(self.run.ai_calls, 1)
        self.assertGreater(self.run.estimated_cost, 0)

    @patch("copilot.ai_service.genai.Client")
    def test_provider_errors_and_token_limit(self, client):
        from copilot.ai_service import generate
        call = client.return_value.__enter__.return_value.interactions.create
        rate = RuntimeError("private")
        rate.status_code = 429
        for exc, reason in [(TimeoutException("private"), "timed out"), (rate, "rate limit")]:
            call.side_effect = exc
            with self.assertRaisesRegex(RunError, reason):
                generate("hi", {}, 1)
        from django.conf import settings
        self.assertEqual(call.call_args.kwargs["generation_config"]["max_output_tokens"],
                         settings.MAX_AI_OUTPUT_TOKENS)
        self.assertEqual(client.call_args.kwargs["http_options"]["retry_options"]["attempts"], 1)
