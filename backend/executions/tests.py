from django.contrib.auth import get_user_model

from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token

from workflows.models import Workflow, WorkflowVersion
from .models import WorkflowRun


User = get_user_model()


class DashboardTests(APITestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="dashboard_user",
            password="DashboardTest@123",
        )

        self.other_user = User.objects.create_user(
            username="another_user",
            password="AnotherTest@123",
        )

        self.url = "/api/executions/dashboard/"

        self.workflow = Workflow.objects.create(
            owner=self.user,
            name="My Workflow",
        )

        self.version = WorkflowVersion.objects.create(
            workflow=self.workflow,
            version_number=1,
            created_by=self.user,
        )

        self.workflow.active_version = self.version
        self.workflow.is_active = True
        self.workflow.save()

        WorkflowRun.objects.create(
            workflow=self.workflow,
            version=self.version,
            trigger_type="manual",
            status="success",
        )

        WorkflowRun.objects.create(
            workflow=self.workflow,
            version=self.version,
            trigger_type="manual",
            status="failed",
        )

        Workflow.objects.create(
            owner=self.other_user,
            name="Private Workflow",
        )

    def authenticate_client(self):

        token, _ = Token.objects.get_or_create(
            user=self.user
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

    def test_dashboard_requires_authentication(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_dashboard_statistics(self):

        self.authenticate_client()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["total_workflows"], 1
        )

        self.assertEqual(
            response.data["active_workflows"], 1
        )

        self.assertEqual(
            response.data["total_runs"], 2
        )

        self.assertEqual(
            response.data["successful_runs"], 1
        )

        self.assertEqual(
            response.data["failed_runs"], 1
        )

    def test_dashboard_owner_isolation(self):

        self.authenticate_client()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["total_workflows"], 1
        )

        self.assertEqual(
            len(response.data["recent_runs"]), 2
        )

        for run in response.data["recent_runs"]:

            self.assertEqual(
                run["workflow__name"],
                "My Workflow",
            )