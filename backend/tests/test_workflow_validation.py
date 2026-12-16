from django.test import SimpleTestCase, override_settings

from engine.graph import get_topological_order
from engine.validator import validate_workflow


def node(key, kind="transform", **config):
    return {"id": key, "name": key, "type": kind, "config": config}


def edge(source, target, handle=None):
    result = {"id": source + target, "source": source, "target": target}
    if handle:
        result["sourceHandle"] = handle
    return result


def starter():
    return {
        "nodes": [
            node("start", "trigger", trigger_type="manual", sample_data={}),
            node("a", mapping={"message": "{{start.customer.message}}"}),
        ],
        "edges": [edge("start", "a")],
    }


class SchemaTests(SimpleTestCase):
    def setUp(self):
        self.flow = starter()

    def check_invalid(self, phrase):
        errors = validate_workflow(self.flow)
        self.assertIn(phrase, " ".join(errors))

    def test_manual_linear(self):
        self.assertEqual(validate_workflow(self.flow), [])

    def test_webhook_and_schedule(self):
        for trigger in [dict(trigger_type="webhook"), dict(trigger_type="schedule", interval_seconds=60)]:
            self.flow["nodes"][0]["config"] = trigger
            self.assertEqual(validate_workflow(self.flow), [])

    def test_actions(self):
        for action in [
            node("a", "http", method="POST", url="https://example.org", body={}, timeout=1),
            node("a", "email", to="a@example.org", subject="Hello", body="{{start.body}}"),
            node("a", "storage", collection="contacts", data={}),
            node("a", "ai", operation="classify", input="Hi", categories=["sales"]),
            node("a", "ai", operation="extract", input="Hi", fields=["name"]),
            node("a", "ai", operation="summarize", input="Hi"),
            node("a", "ai", operation="write", input="Hi", instructions="Reply"),
        ]:
            with self.subTest(kind=action["type"]):
                self.flow["nodes"][1] = action
                self.assertEqual(validate_workflow(self.flow), [])

    def test_configuration(self):
        for action in [node("a", "unknown"), node("a"), node("a", mapping=[]),
                       node("a", "condition", operator="bad"),
                       node("a", "ai", operation="classify", input="Hi"),
                       node("a", "http", method="GET", url="https://example.org", timeout=99999)]:
            self.flow["nodes"][1] = action
            self.assertTrue(validate_workflow(self.flow))

    def test_secrets(self):
        for config in [{"headers": {"X-API-Key": "private"}}, {"body": {"password": "private"}},
                       {"headers": {"Authorization": "private"}}, {"api_key": "private"}]:
            self.flow["nodes"][1] = node("a", "http", url="https://example.org", method="GET", **config)
            self.check_invalid("credential_id")
            self.assertNotIn("private", str(validate_workflow(self.flow)))

    def test_duplicate_node(self):
        self.flow["nodes"].append(node("a"))
        self.check_invalid("Duplicate node")

    def test_size_and_metadata_limits(self):
        self.flow["change_summary"] = "x" * 501
        self.check_invalid("500")
        self.flow["nodes"][0]["config"]["sample_data"] = {"data": "x" * 262144}
        self.check_invalid("256 KB")

    def test_duplicate_edge(self):
        self.flow["edges"] *= 2
        self.check_invalid("Duplicate edge")

    def test_malformed(self):
        for field in ("nodes", "edges"):
            for value in [None, {}, ["x"], [{"id": []}]]:
                self.assertTrue(validate_workflow({**starter(), field: value}))
        self.flow["nodes"][0]["position"] = {"x": True, "y": 1}
        self.check_invalid("coordinates")

    def test_references(self):
        for value in ("{{missing.x}}", "{{start}}", "{{a.x}}", "{{start.x}", "{{start..x}}"):
            self.flow["nodes"][1]["config"]["mapping"]["x"] = value
            self.assertTrue(validate_workflow(self.flow))

    @override_settings(MAX_WORKFLOW_NODES=1)
    def test_limit(self):
        self.check_invalid("at most 1")

    def test_interval(self):
        for value in (False, -1, 0, 1.5, "60", 999999999):
            self.flow["nodes"][0]["config"] = dict(trigger_type="schedule", interval_seconds=value)
            self.check_invalid("interval_seconds")

    def test_missing_trigger(self):
        self.flow["nodes"].pop(0)
        self.check_invalid("exactly one")

    def test_multiple_triggers(self):
        self.flow["nodes"].append(node("b", "trigger", trigger_type="webhook"))
        self.check_invalid("exactly one")

    def test_incoming_trigger(self):
        self.flow["edges"].append(edge("a", "start"))
        self.check_invalid("incoming")

    def test_missing_endpoints(self):
        for connection in [edge("x", "a"), edge("a", "x")]:
            self.flow["edges"] = [connection]
            self.check_invalid("missing node")

    def test_duplicate_connection(self):
        self.flow["edges"].append(dict(edge("start", "a"), id="other"))
        self.check_invalid("Duplicate connection")

    def test_self_connection(self):
        self.flow["edges"].append(edge("a", "a"))
        self.check_invalid("itself")

    def test_cycles(self):
        for path in ("aba", "abca"):
            flow = starter()
            for key in path[1:-1]:
                flow["nodes"].append(node(key, mapping={}))
            for source, target in zip(path, path[1:]):
                flow["edges"].append(edge(source, target))
            self.assertIn("cycle", validate_workflow(flow)[0])

    def test_disconnected(self):
        self.flow["edges"] = []
        self.check_invalid("unreachable")

    def test_implicit_branch(self):
        self.flow["nodes"].append(node("b", mapping={}))
        self.flow["edges"].append(edge("start", "b"))
        self.check_invalid("Only conditions")

    def test_branches_and_join(self):
        nodes = self.flow["nodes"]
        edges = self.flow["edges"]
        nodes[1] = node("a", "condition", operator="equals", left="{{start.x}}", right=1)
        nodes.extend([node("b", mapping={}), node("c", mapping={})])
        edges.append(edge("a", "b", "true"))
        self.check_invalid("needs true")
        edges.append(edge("a", "c", "true"))
        self.check_invalid("Duplicate branch")
        edges[-1]["sourceHandle"] = "other"
        self.check_invalid("sourceHandle")
        edges[-1]["sourceHandle"] = "false"
        self.assertEqual(validate_workflow(self.flow), [])
        nodes[3]["config"]["mapping"]["x"] = "{{b.x}}"
        self.check_invalid("upstream")
        nodes[3]["config"]["mapping"].clear()
        nodes.append(node("end", mapping={}))
        edges.extend([edge("b", "end"), edge("c", "end")])
        self.assertEqual(validate_workflow(self.flow), [])
        self.assertEqual(get_topological_order([n["id"] for n in nodes], edges)[-1], "end")
        nodes[1]["config"]["operator"] = "bad"
        self.check_invalid("operator")
