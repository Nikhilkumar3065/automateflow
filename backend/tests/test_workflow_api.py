from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from credentials.models import Credential
from executions.models import WorkflowRun
from workflows.models import Workflow
from .test_workflow_validation import edge, node, starter


class WorkflowTests(APITestCase):
    root = "/api/workflows/"

    def setUp(self):
        self.user = User.objects.create(username="owner")
        self.other = User.objects.create(username="other")
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        self.flow = Workflow.objects.create(owner=self.user, name="Contact Classification")
        self.url = self.root + str(self.flow.pk) + "/"

    def post(self, path, data, status=200):
        response = self.client.post(self.url + path + "/", data, format="json")
        self.assertEqual(response.status_code, status, response.data)
        return response.data

    def save(self):
        return self.post("versions", starter(), 201)["id"]

    def stats(self, total, active):
        data = self.client.get("/api/executions/dashboard/").data
        self.assertEqual((data["total_workflows"], data["active_workflows"], data["total_runs"]),
                         (total, active, 0))

    def test_anonymous(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.root).status_code, 401)
        self.assertEqual(self.client.post(self.url + "activate/").status_code, 401)

    def test_create_list_edit_delete(self):
        Workflow.objects.create(owner=self.other, name="Hidden")
        result = self.client.post(self.root, {"name": "New", "owner": self.other.pk,
                                              "is_active": True}, format="json")
        self.assertEqual(result.status_code, 201)
        self.assertFalse(result.data["is_active"])
        self.assertNotIn("webhook_token", result.data)
        self.assertEqual(len(self.client.get(self.root).data), 2)
        self.stats(2, 0)
        self.assertEqual(self.client.patch(self.url, {"owner": self.other.pk}).status_code, 400)
        self.assertEqual(self.client.patch(self.url, {"name": "Edited"}).data["name"], "Edited")
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.stats(1, 0)

    def test_isolation(self):
        key = self.save()
        self.client.force_authenticate(self.other)
        for path in ["", "versions/", f"versions/{key}/"]:
            self.assertEqual(self.client.get(self.url + path).status_code, 404)
        for path in ["versions", "activate", "deactivate", "undo", "validate"]:
            self.post(path, {"version_id": key}, 404)
        self.assertEqual(self.client.patch(self.url, {"name": "x"}).status_code, 404)
        self.assertEqual(self.client.delete(self.url).status_code, 404)

    def test_cross_workflow(self):
        other = Workflow.objects.create(owner=self.user, name="Second")
        version = other.versions.create(version_number=1, **starter())
        for path in ["activate", "undo"]:
            self.post(path, {"version_id": version.pk}, 404)
        self.assertEqual(self.client.get(self.url + f"versions/{version.pk}/").status_code, 404)

    def test_lifecycle(self):
        self.assertTrue(self.post("validate", starter())["valid"])
        first = self.save()
        self.post("activate", {"version_id": first})
        self.stats(1, 1)
        self.assertEqual(self.client.delete(self.url).status_code, 409)
        changed = starter()
        changed["nodes"][1]["name"] = "Changed"
        second = self.post("versions", changed, 201)
        self.assertEqual(second["version_number"], 2)
        self.assertEqual(self.client.get(self.url).data["active_version"], 1)
        restored = self.post("undo", {"version_id": first}, 201)
        self.assertEqual(restored["version_number"], 3)
        self.assertEqual(restored["nodes"], starter()["nodes"])
        self.assertEqual(restored["change_summary"], "Restored from Version 1")
        self.assertEqual(self.client.get(self.url).data["active_version"], 1)
        self.assertEqual(self.client.get(self.url).data["latest_version"], 3)
        self.assertEqual(len(self.client.get(self.url + "versions/").data), 3)
        self.assertFalse(self.post("deactivate", {})["is_active"])
        self.flow.refresh_from_db()
        self.assertEqual(self.flow.active_version_id, first)
        self.stats(1, 0)
        self.assertEqual(self.client.delete(self.url).status_code, 204)

    def test_immutable(self):
        url = self.url + f"versions/{self.save()}/"
        self.assertEqual(self.client.patch(url, {"nodes": []}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertEqual(self.client.get(url).data["nodes"], starter()["nodes"])

    def test_history_protected(self):
        WorkflowRun.objects.create(workflow=self.flow, version_id=self.save(), trigger_type="manual")
        self.assertEqual(self.client.delete(self.url).status_code, 409)
        self.assertTrue(self.flow.runs.exists())

    def test_cyclic_version_rejected(self):
        first = self.save()
        self.post("activate", {"version_id": first})
        bad = starter()
        bad["nodes"].append(node("b", mapping={}))
        bad["edges"].extend([edge("a", "b"), edge("b", "a")])
        self.assertFalse(self.post("validate", bad, 400)["valid"])
        self.post("versions", bad, 400)
        version = self.flow.versions.create(version_number=2, **bad)
        result = self.post("activate", {"version_id": version.pk}, 400)
        self.assertIn("cycle", result["errors"][0])
        self.flow.refresh_from_db()
        self.assertEqual(self.flow.active_version_id, first)

    def test_credentials(self):
        config = starter()
        for user, status in [(self.other, 400), (self.user, 200)]:
            credential = Credential.objects.create(owner=user, name="Test", credential_type="api_key")
            config["nodes"][1] = node("a", "http", method="GET", url="https://example.org",
                                      credential_id=credential.pk)
            self.post("validate", config, status)
