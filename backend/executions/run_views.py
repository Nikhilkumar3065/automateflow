import json
import uuid
from django.conf import settings
from .webhooks import accept_webhook, EventConflict

from django.db import DatabaseError, transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from engine.redactor import redact
from engine.executor import retry_reason
from django.utils import timezone
from workflows.models import Workflow
from .models import Schedule, WorkflowRun
from .action_views import usage
from .services import MAX_INPUT, RunError, check_version, queue_run


def read_input(request, manual=False):
    # Bound the request before decoding it, even for deeply nested malformed JSON.
    raw = request.read(MAX_INPUT + 1)
    if not raw and manual:
        return {}
    if len(raw) > MAX_INPUT:
        raise RunError("Input exceeds 256 KiB.")
    if request.content_type != "application/json":
        raise RunError("Send an application/json object.")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        raise RunError("Invalid JSON.")
    if not isinstance(value, dict):
        raise RunError("Input must be a JSON object.")
    return value


class ManualRun(APIView):
    def post(self, request, pk):
        try:
            data = read_input(request, manual=True)
            if set(data) - {"input_data"}:
                raise RunError("Only input_data can be supplied.")
            with transaction.atomic():
                flow = get_object_or_404(Workflow.objects.select_for_update(), pk=pk, owner=request.user)
                if "input_data" in data:
                    run = queue_run(flow, "manual", data["input_data"])
                else:
                    run = queue_run(flow, "manual")
        except RunError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response({"run_id": run.pk, "status": run.status, "trigger_type": run.trigger_type,
                         "version_number": run.version.version_number}, status=202)


class Webhook(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    renderer_classes = [JSONRenderer]

    def post(self, request, token=""):
        try:
            key = uuid.UUID(token)
            data = read_input(request)
            run, duplicate = accept_webhook(key, data, request.headers.get("Idempotency-Key"))
        except EventConflict as exc:
            return Response({"detail": str(exc)}, status=409)
        except (ValueError, Workflow.DoesNotExist):
            return Response({"detail": "Webhook unavailable."}, status=404)
        except RunError:
            return Response({"detail": "Webhook request rejected. Check JSON and trigger."}, status=400)
        except DatabaseError:
            return Response({"detail": "Webhook temporarily unavailable."}, status=503)
        return Response({"run_id": run.pk, "status": run.status, "duplicate": duplicate},
                        status=200 if duplicate else 202)


class WebhookURL(APIView):
    renderer_classes = [JSONRenderer]

    def get(self, request, pk):
        flow = get_object_or_404(Workflow, pk=pk, owner=request.user, is_active=True)
        try:
            check_version(flow, flow.active_version, "webhook")
        except RunError:
            return Response({"detail": "Activate a webhook version first."}, status=400)
        url = reverse("webhook", kwargs={"token": str(flow.webhook_token)})
        return Response({"url": request.build_absolute_uri(url)},
                        headers={"Cache-Control": "private, no-store"})


class ScheduleInfo(APIView):
    def get(self, request, pk):
        row = get_object_or_404(Schedule, workflow_id=pk, workflow__owner=request.user)
        return Response({"interval_seconds": row.interval_seconds, "is_enabled": row.is_enabled,
                         "next_run_at": row.next_run_at, "last_run_at": row.last_run_at})


def owned_runs(user):
    return WorkflowRun.objects.filter(workflow__owner=user).select_related("workflow", "version")


def run_info(run):
    duration = None
    if run.started_at:
        duration = int(((run.finished_at or timezone.now()) - run.started_at).total_seconds() * 1000)
    return {
        "id": run.pk, "workflow_id": run.workflow_id, "workflow_name": run.workflow.name,
        "version_number": run.version.version_number, "trigger_type": run.trigger_type,
        "status": run.status, "created_at": run.created_at, "started_at": run.started_at,
        "finished_at": run.finished_at, "duration_ms": duration, "failed_node": run.failed_node,
        "retry_count": run.retry_count,
        "next_attempt_at": run.next_attempt_at if run.status == "retrying" or (
            run.status == "queued" and run.current_node and run.next_attempt_at > timezone.now()) else None,
    }


class Runs(APIView):
    def get(self, request):
        rows = owned_runs(request.user).defer("execution_state", "input_data", "output_data",
                                              "version__nodes", "version__edges")
        return Response([redact(run_info(row), row.workflow.webhook_token) for row in rows[:100]])


class RunDetail(APIView):
    def get(self, request, run_id):
        run = get_object_or_404(owned_runs(request.user), pk=run_id)
        data = run_info(run)
        state = run.execution_state if isinstance(run.execution_state, dict) else {}
        data.update(max_attempts=settings.MAX_STEP_ATTEMPTS, executed_steps=run.executed_steps,
                    total_nodes=len(run.version.nodes), recovery_count=state.get("recovery_count", 0),
                    last_recovered_at=state.get("last_recovered_at"),
                    last_recovery_reason=state.get("last_recovery_reason"),
                    interrupted_attempt=state.get("interrupted_attempt"))
        data.update(usage=usage(run), max_ai_calls=settings.MAX_AI_CALLS,
                    max_cost_usd=str(settings.MAX_AI_COST), deadline_at=run.deadline_at,
                    manual_remaining=int("manual_retry" not in state))
        if run.status == "failed":
            reason = retry_reason(run)
            data.update(can_retry=not reason, retry_reason=reason)
        data.update(version_id=run.version_id, input_data=run.input_data, output_data=run.output_data,
                    current_node=run.current_node, error_message=run.error_message,
                    steps=list(run.step_runs.values(
                        "node_id", "node_name", "node_type", "attempt", "status", "input_data",
                        "output_data", "error_message", "started_at", "finished_at", "duration_ms",
                    )))
        attempts = [step["attempt"] for step in data["steps"]
                    if step["node_id"] == (run.current_node or run.failed_node)]
        data["current_attempt"] = max(attempts, default=0) or None
        return Response(redact(data, run.workflow.webhook_token))


class RetryRun(APIView):
    @transaction.atomic
    def post(self, request, run_id):
        run = get_object_or_404(owned_runs(request.user).select_for_update(of=("self",)), pk=run_id)
        reason = retry_reason(run)
        if reason:
            return Response({"detail": reason}, status=409)
        state = run.execution_state
        state.pop("temporary_failure")
        state["manual_retry"] = state["resume"]
        now = timezone.now()
        changed = WorkflowRun.objects.filter(pk=run.pk, status="failed", deadline_at__gt=now).update(
            status="queued", execution_state=state, next_attempt_at=max(now, run.next_attempt_at),
            retry_count=run.retry_count + 1, finished_at=None, failed_node="",
            error_message="", current_node=run.failed_node,
            worker_id="", lease_expires_at=None, updated_at=now)
        if not changed:
            return Response({"detail": "Run changed or expired. Refresh the run."}, status=409)
        return Response({"run_id": run.pk, "status": "queued"}, status=202)
