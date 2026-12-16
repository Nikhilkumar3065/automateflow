from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from workflows.models import Workflow
from .models import WorkflowRun


class DashboardView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        workflows = Workflow.objects.filter(
            owner=request.user
        )

        runs = WorkflowRun.objects.filter(
            workflow__owner=request.user
        )

        recent_runs = runs.order_by(
            "-created_at"
        ).values(
            "id",
            "workflow__name",
            "trigger_type",
            "status",
            "created_at",
            "finished_at",
        )[:5]

        return Response({
            "total_workflows": workflows.count(),

            "active_workflows": workflows.filter(
                is_active=True
            ).count(),

            "total_runs": runs.count(),

            "successful_runs": runs.filter(
                status=WorkflowRun.Status.SUCCESS
            ).count(),

            "failed_runs": runs.filter(
                status=WorkflowRun.Status.FAILED
            ).count(),

            "recent_runs": list(recent_runs),
        })