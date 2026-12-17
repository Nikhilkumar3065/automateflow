import json
import re
from copy import deepcopy

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from engine.executor import retry_reason
from engine.redactor import MASK
from engine.schemas import require
from engine.steps.ai import output_model
from engine.validator import validate_workflow
from executions.run_views import owned_runs, read_input
from executions.services import RunError
from workflows.models import Workflow
from workflows.views import append_version
from . import service
from .checks import check_intent, check_references
from .models import FixProposal
from .repairs import FIELDS, TYPE_ERRORS, numeric_operand, observed, patch


def definition(version):
    return {"nodes": version.nodes, "edges": version.edges}


def validate(graph, user):
    errors = validate_workflow(graph, user)
    if errors:
        raise ValueError(errors[0])


def generation(answer, prompt, user, clean):
    for question in answer["missing"]:
        require(not re.search(r"(?i)\b(credentials?|api[ _-]?keys?|passwords?|access tokens?)\b", question),
                "Ask about public service details only. Do not request credentials.")
    graph = {k: answer.pop(k) for k in ("name", "description", "nodes", "edges")}
    for node in graph["nodes"]:
        node["config"] = json.loads(node.pop("config_json"))
    validate(graph, user)
    require(clean(graph) == graph and MASK not in json.dumps(graph), "Remove sensitive values and credentials.")
    for node in graph["nodes"]:
        config = node["config"]
        kind = node["type"]
        if kind in ("http", "email"):
            destination = config["url" if kind == "http" else "to"]
            literal = re.search(r"(?<![\w@./-])" + re.escape(destination) + r"(?=$|\s|[,.!?;)](?:\s|$))", prompt)
            require(literal and "{{" not in destination,
                    "Omit the action and ask for its exact literal destination.")
            if kind == "email":
                try:
                    validate_email(destination)
                except ValidationError:
                    raise ValueError("Invalid email destination.") from None
        if kind == "storage":
            require(re.fullmatch(r"[\w-]{1,100}", config["collection"], re.ASCII),
                    "Use a simple collection name.")
        if kind == "ai":
            require("output_schema" not in config, "Omit output_schema.")
            output_model(config)
    check_references(graph)
    check_intent(clean(prompt), graph["nodes"])
    return dict(answer, definition=graph)


def label_nodes(context):
    """Give canvas UUIDs distinct names before the normal UUID redaction."""
    graph = context["definition"]
    ids = {node["id"] for node in graph["nodes"]}
    aliases = {}
    for index, node in enumerate(graph["nodes"], 1):
        key = node["id"]
        if not re.fullmatch(r"(?i)[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", key):
            continue
        label = f"step_{index}"
        while label in ids:
            label += "_"
        aliases[label] = key
    if not aliases:
        return context, aliases

    # Replace only structural identifiers and references, never arbitrary input values.
    context = deepcopy(context)
    graph = context["definition"]
    labels = {key: label for label, key in aliases.items()}

    def references(value):
        if isinstance(value, dict):
            return {k: references(v) for k, v in value.items()}
        if isinstance(value, list):
            return [references(v) for v in value]
        if isinstance(value, str):
            for key, label in labels.items():
                value = value.replace("{{" + key + ".", "{{" + label + ".")
        return value

    for node in graph["nodes"]:
        node["id"] = labels.get(node["id"], node["id"])
        node["config"] = references(node["config"])
    for edge in graph["edges"]:
        for field in ("source", "target"):
            edge[field] = labels.get(edge[field], edge[field])
    if "failed_node" in context:
        context["failed_node"] = labels.get(context["failed_node"], context["failed_node"])
        context["error"] = references(context["error"])
        for attempt in context["attempts"]:
            attempt["node"] = labels.get(attempt["node"], attempt["node"])
            attempt["error"] = references(attempt["error"])
    return context, aliases


def evidence(run):
    state = run.execution_state
    attempts = []
    for step in run.step_runs.all():
        item = dict(node=step.node_id, attempt=step.attempt, status=step.status, error=step.error_message)
        if step.node_id == run.failed_node:
            item["input"] = step.input_data
        if step.status == "success":
            item["output"] = step.output_data
        attempts.append(item)
    return dict(version=run.version.version_number, definition=definition(run.version),
                failed_node=run.failed_node, error=run.error_message, attempts=attempts,
                retry_blocked_by=retry_reason(run), retries=run.retry_count,
                max_attempts=settings.MAX_STEP_ATTEMPTS, deadline=str(run.deadline_at),
                recoveries=state.get("recovery_count", 0), recovery=state.get("last_recovery_reason"),
                max_ai_calls=settings.MAX_AI_CALLS, max_cost=settings.MAX_AI_COST)


@transaction.atomic
def decide(user, pk, accept):
    proposals = FixProposal.objects.filter(base__workflow__owner=user, run__workflow__owner=user)
    proposal = get_object_or_404(proposals.select_for_update(of=("self",)), pk=pk)
    if proposal.status != "pending":
        return Response({"detail": "Proposal already decided."}, status=409)
    if accept:
        flow = get_object_or_404(Workflow.objects.select_for_update(), pk=proposal.base.workflow_id, owner=user)
        run = get_object_or_404(flow.runs.select_for_update(), pk=proposal.run_id, version=proposal.base)
        if flow.versions.first() != proposal.base or run.status != "failed":
            return Response({"detail": "Version or run changed. Review the latest draft."}, status=409)
        graph, _ = patch(run, proposal.original, proposal.replacement, user)
        graph["change_summary"] = f"Corrected mapping on {run.failed_node} from v{proposal.base.version_number}"
        result = append_version(flow, graph, user)
        if result.status_code != 201:
            return result
        proposal.status = "accepted"
    else:
        proposal.status = "rejected"
        result = Response({"status": "rejected"})
    proposal.save(update_fields=["status"])
    return result


class Copilot(APIView):
    action = ""

    def post(self, request):
        usage = []
        try:
            data = read_input(request)
            require(isinstance(data, dict), "Expected JSON object.")
            if self.action in ("accept-fix", "reject-fix"):
                return decide(request.user, data.get("proposal_id"), self.action == "accept-fix")
            result = self.respond(request.user, data, usage)
            return Response(dict(result, usage=usage))
        except UnicodeError:
            return Response({"detail": "Invalid text encoding.", "usage": usage}, status=400)
        except (RunError, ValueError) as exc:
            return Response({"detail": str(exc)[:500], "usage": usage}, status=400)
        except (TypeError, OverflowError, RecursionError, ValidationError, AttributeError):
            return Response({"detail": "Invalid request or response.", "usage": usage}, status=400)

    def respond(self, user, data, usage, trace=None):
        clean = service.sanitizer(user)

        def ask(task, context, model):
            return service.ask(user, task, context, model, usage, clean)

        if self.action == "generate":
            prompt = data.get("prompt")
            require(isinstance(prompt, str) and 0 < len(prompt.strip()) <= 4000, "Enter 1–4000 characters.")
            context = {"request": prompt}
            for attempt in range(2):
                try:
                    answer = ask("", context, service.Generation)
                    if trace is not None:
                        trace.append({"attempt": attempt + 1, "answer": deepcopy(answer)})
                    return generation(answer, prompt, user, clean)
                except ValueError as exc:
                    if trace is not None:
                        trace.append({"attempt": attempt + 1, "validation_error": str(exc)[:500]})
                    if attempt:
                        raise
                    context["validation_error_to_correct"] = str(exc)[:500]
        if self.action == "explain":
            flow = get_object_or_404(Workflow, pk=data.get("workflow_id"), owner=user)
            if "version_id" in data:
                version = get_object_or_404(flow.versions, pk=data["version_id"])
                active = flow.is_active and version == flow.active_version
                label = f"{'Active' if active else 'Historical'} v{version.version_number}"
                graph = definition(version)
            else:
                graph, label = data.get("definition"), "Local draft"
                validate(graph, user)
            context, _ = label_nodes({"selection": label, "definition": graph})
            return dict(ask(service.EXPLAIN, context, service.Answer),
                        selection=label)
        run = get_object_or_404(owned_runs(user), pk=data.get("run_id"), status="failed")
        require(run.version.workflow_id == run.workflow_id, "Invalid pinned version.")
        info, aliases = label_nodes(evidence(run))
        if self.action == "explain-failure":
            return ask(service.FAILURE, info, service.Diagnosis)
        fallback = {"explanation": "No safe automatic change. Review the failed input and expected fields. "
                                   "Check provider availability, permissions and limits before retrying."}
        node = next((n for n in run.version.nodes if n["id"] == run.failed_node), None)
        if run.execution_state.get("temporary_failure") or not node or node["type"] not in FIELDS:
            return fallback
        require(run.workflow.versions.first() == run.version, "A newer draft already exists.")
        if run.error_message in TYPE_ERRORS:
            original = numeric_operand(node, observed(run))
            if not original:
                return fallback
            replacement = "integer"
            answer = {"explanation": f"The {original} threshold is text but the other operand is numeric. "
                                     "Use the same value as an integer and review both branches."}
        elif run.error_message.startswith("Missing data reference: "):
            if node["type"] == "http" and (node["config"]["method"] != "GET"
                                           or "credential_id" in node["config"]):
                return fallback
            answer = ask(service.FAILURE + service.FIX, info, service.Repair)
            original, replacement = answer.pop("original"), answer.pop("replacement")
            for label, key in aliases.items():
                original = original.replace("{{" + label + ".", "{{" + key + ".")
                replacement = replacement.replace("{{" + label + ".", "{{" + key + ".")
            if not original and not replacement:
                return answer
        else:
            return fallback
        graph, diff = patch(run, original, replacement, user)
        proposal = FixProposal.objects.create(run=run, base=run.version, original=original, replacement=replacement)
        return dict(answer, base=run.version.version_number, proposal_id=proposal.pk,
                    diff=diff, definition=graph)
