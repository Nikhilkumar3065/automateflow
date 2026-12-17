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

from engine.data_mapper import resolve
from engine.executor import retry_reason
from engine.redactor import MASK
from engine.schemas import REFERENCE, require
from engine.steps.ai import output_model
from engine.validator import validate_workflow
from executions.run_views import owned_runs, read_input
from executions.services import RunError
from workflows.models import Workflow
from workflows.views import append_version
from . import service
from .models import FixProposal


def definition(version):
    return {"nodes": version.nodes, "edges": version.edges}


def validate(graph, user):
    errors = validate_workflow(graph, user)
    if errors:
        raise ValueError(errors[0])


def check_references(nodes):
    known = {}
    samples = {}
    for node in nodes:
        config = node["config"]
        kind = node["type"]
        if kind == "trigger" and config["trigger_type"] == "manual":
            known[node["id"]] = config["sample_data"]
            samples[node["id"]] = config["sample_data"]
        elif kind == "transform":
            known[node["id"]] = config["mapping"]
        elif kind == "ai":
            known[node["id"]] = output_model(config).model_fields
        elif kind in ("condition", "storage", "email", "http"):
            known[node["id"]] = {
                "condition": ("result", "branch"), "storage": ("saved", "record_id", "collection"),
                "email": ("sent", "recipient", "subject"), "http": ("status_code", "body"),
            }[kind]
    for node in nodes:
        for match in REFERENCE.finditer(json.dumps(node["config"])):
            source, field, *_ = match.group()[2:-2].split(".")
            if source in known:
                require(field in known[source], f"{source} outputs only {list(known[source])} directly.")
            if source in samples:
                try:
                    resolve(match.group(), samples)
                except RunError as exc:
                    raise ValueError(str(exc)) from None


def generation(answer, prompt, user, clean):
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
    check_references(graph["nodes"])
    return dict(answer, definition=graph)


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


def patch(run, original, replacement, user):
    require(run.status == "failed" and not run.execution_state.get("temporary_failure")
            and run.error_message == "Missing data reference: " + original,
            "Only confirmed missing references can be repaired.")
    old, new = REFERENCE.fullmatch(original), REFERENCE.fullmatch(replacement)
    require(old and new and old[1] == new[1] and original != replacement,
            "Choose an observed field from the same node.")
    graph = deepcopy(definition(run.version))
    node = next((n for n in graph["nodes"] if n["id"] == run.failed_node), None)
    require(node and node["type"] in ("storage", "transform"), "Only data mappings can be repaired.")
    field = "data" if node["type"] == "storage" else "mapping"
    before = deepcopy(node["config"])

    def replace(value):
        if isinstance(value, dict):
            return {k: replace(v) for k, v in value.items()}
        if isinstance(value, list):
            return [replace(v) for v in value]
        return value.replace(original, replacement) if isinstance(value, str) else value

    node["config"][field] = replace(before[field])
    require(node["config"] != before, "No matching mapping.")
    validate(graph, user)
    outputs = {s.node_id: s.output_data for s in run.step_runs.filter(status="success")}
    resolve(node["config"], outputs)
    return graph, dict(node=node["id"], before=before, after=node["config"],
                       connections_changed=False, validation="Valid")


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

    def respond(self, user, data, usage):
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
                    return generation(answer, prompt, user, clean)
                except ValueError as exc:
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
            return dict(ask(service.EXPLAIN, {"selection": label, "definition": graph}, service.Answer),
                        selection=label)
        run = get_object_or_404(owned_runs(user), pk=data.get("run_id"), status="failed")
        require(run.version.workflow_id == run.workflow_id, "Invalid pinned version.")
        info = evidence(run)
        if self.action == "explain-failure":
            return ask(service.FAILURE, info, service.Diagnosis)
        if run.execution_state.get("temporary_failure") or not run.error_message.startswith("Missing data reference: "):
            return {"explanation": "No safe mapping change identified. Check retry eligibility and the failure details."}
        require(run.workflow.versions.first() == run.version, "A newer draft already exists.")
        answer = ask(service.FAILURE + service.FIX, info, service.Repair)
        original, replacement = answer.pop("original"), answer.pop("replacement")
        if not original and not replacement:
            return answer
        graph, diff = patch(run, original, replacement, user)
        proposal = FixProposal.objects.create(run=run, base=run.version, original=original, replacement=replacement)
        return dict(answer, base=run.version.version_number, proposal_id=proposal.pk,
                    diff=diff, definition=graph)
