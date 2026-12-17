from datetime import timedelta
from time import monotonic

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from engine.executor import check_deadline, prepare, process_node
from engine.redactor import redact, run_redact
from engine.schemas import FIELDS, validate_node_config
from engine.validator import valid_id
from workflows.models import Workflow
from .models import StoredRecord, WorkflowRun, AITestBudget
from django.db import transaction
from decimal import Decimal
from engine.steps.ai import plan_request
from .services import RunError, validate_input


def record_data(record):
    return redact({
        "id": record.pk, "workflow_id": record.workflow_id, "workflow_name": record.workflow.name,
        "collection": record.collection, "run_id": record.run_id, "node_id": record.node_id,
        "data": record.data, "created_at": record.created_at,
    }, record.workflow.webhook_token)


class Records(APIView):
    def get(self, request, pk=None):
        rows = StoredRecord.objects.select_related("workflow").filter(workflow__owner=request.user)
        if pk is not None:
            return Response(record_data(get_object_or_404(rows, pk=pk)))
        if request.query_params.get("collection"):
            rows = rows.filter(collection=request.query_params["collection"])
        return Response([record_data(row) for row in rows[:100]])


class TestRate(UserRateThrottle):
    scope = "step"
    rate = "20/min"


class AIRate(UserRateThrottle):
    scope = "ai_test"
    rate = "3/min"


@transaction.atomic
def reserve_preview(config, run):
    _, _, _, amount = plan_request(config, run)
    budget, _ = AITestBudget.objects.select_for_update().get_or_create(owner=run.workflow.owner)
    now = timezone.now().timestamp()
    recent = [item for item in budget.reservations if item[0] > now - 60]
    if (len(recent) >= min(3, settings.MAX_AI_CALLS)
            or sum(Decimal(item[1]) for item in recent) + amount > Decimal(str(settings.MAX_AI_COST))):
        raise RunError("AI test call or cost limit reached. Wait one minute.")
    budget.reservations = recent + [[now, str(amount)]]
    budget.save(update_fields=["reservations"])


def selected_node(data, owner):
    nodes = data.get("nodes")
    key = data.get("node_id")
    if not isinstance(nodes, list) or len(nodes) > settings.MAX_WORKFLOW_NODES or not valid_id(key):
        raise RunError("Select a valid node.")
    indexed = {}
    for node in nodes:
        if not isinstance(node, dict) or not valid_id(node.get("id")) or node["id"] in indexed:
            raise RunError("Check node IDs.")
        indexed[node["id"]] = node
    node = indexed.get(key)
    if not node or not isinstance(node.get("type"), str) or node["type"] not in FIELDS:
        raise RunError("Unknown node type or ID.")
    # Other parts of an unfinished draft need not be executable.
    parents = {k: set() for k in indexed}
    if not isinstance(data.get("edges", []), list):
        raise RunError("Invalid draft edges.")
    for edge in data.get("edges", []):
        if not isinstance(edge, dict) or not valid_id(edge.get("source")) or not valid_id(edge.get("target")):
            raise RunError("Invalid draft edge.")
        if edge["source"] in indexed and edge["target"] in indexed:
            parents[edge["target"]].add(edge["source"])
    upstream = set()
    pending = list(parents[key])
    while pending:
        source = pending.pop()
        if source == key:
            raise RunError("The selected node is in a cycle.")
        if source not in upstream:
            upstream.add(source)
            pending.extend(parents[source])
    try:
        validate_node_config(node["type"], node.get("config"), upstream, owner)
    except ValueError as exc:
        raise RunError(str(exc)) from None
    return node


class TestStep(APIView):
    throttle_classes = [TestRate]

    def post(self, request, pk):
        flow = get_object_or_404(Workflow, pk=pk, owner=request.user)
        started = monotonic()
        # Unsaved instance isolates limits and avoids changing run history.
        run = WorkflowRun(workflow=flow, deadline_at=timezone.now() + timedelta(seconds=settings.MAX_RUN_SECONDS))
        result = {"status": "failed", "input": {}, "output": {}}
        try:
            data = request.data
            validate_input(data)
            node = selected_node(data, request.user)
            kind = node["type"]
            if kind in ("http", "email", "ai") and data.get("confirm") is not True:
                raise RunError("Confirm this external action before testing.")
            if kind == "ai" and not AIRate().allow_request(request, self):
                return Response({"detail": "AI test limit reached. Wait one minute."}, status=429)
            outputs = data.get("sample_outputs", {})
            validate_input(outputs)
            for item in data["nodes"]:
                if item.get("type") == "trigger":
                    default = (item.get("config") or {}).get("sample_data", {})
                    sample = data.get("input_data", outputs.get(item["id"], default))
                    validate_input(sample)
                    outputs = {**outputs, item["id"]: sample}
                    if item["id"] == node["id"]:
                        run.input_data = sample
            resolved = prepare(node, run_redact(run, outputs), [], run)
            if kind == "ai":
                reserve_preview(resolved, run)
            result["input"] = resolved
            output = process_node(node, resolved, run, preview=True)
            check_deadline(run)
            validate_input(output)
            result.update(status="success", output=run_redact(run, output))
        except RunError as exc:
            result["error"] = str(exc)
        except Exception:
            result["error"] = "Step test failed. Check the input and service configuration."
        result["duration_ms"] = int((monotonic() - started) * 1000)
        if run.ai_calls:
            result["usage"] = usage(run)
        return Response(redact(result, flow.webhook_token, getattr(run, "_mask_values", ())),
                        status=200 if result["status"] == "success" else 400)


def usage(run):
    return {"calls": run.ai_calls, "input_tokens": run.input_tokens, "output_tokens": run.output_tokens,
            "estimated_cost_usd": str(run.estimated_cost)}
