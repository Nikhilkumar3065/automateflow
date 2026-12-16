from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import DatabaseError, OperationalError, connection, transaction
from django.utils import timezone

from executions.models import WorkflowRun, StepRun
from executions.services import RunError, TemporaryError, check_version, initial_state, validate_input, protected_input
from .retry import retry_time, cycle_start, check_replay
from .redactor import redact
from .data_mapper import resolve
from .schemas import validate_node_config
from .steps.actions import condition, email, storage
from .steps.ai import ai
from .steps.http import http

LEASE = timedelta(seconds=60)


@transaction.atomic
def claim_run(worker_id):
    now = timezone.now()
    rows = WorkflowRun.objects.filter(status__in=["queued", "retrying"], next_attempt_at__lte=now)
    if connection.features.has_select_for_update:
        rows = rows.select_for_update(skip_locked=connection.features.has_select_for_update_skip_locked)
    run = rows.order_by("created_at", "pk").first()
    if not run:
        return None
    if ((run.status == "retrying" and not run.current_node)
            or (run.status == "retrying" or run.started_at or run.step_runs.exists())
            and (not run.started_at or not run.deadline_at)):
        rows.filter(pk=run.pk).update(status="failed", finished_at=now, updated_at=now,
                                     error_message="Missing retry timing or node information.",
                                     failed_node=run.current_node, current_node="", worker_id="",
                                     lease_expires_at=None)
        return None
    started = run.started_at or now
    changed = WorkflowRun.objects.filter(pk=run.pk, status=run.status, next_attempt_at__lte=now).update(
        status="running", worker_id=worker_id, started_at=started,
        deadline_at=run.deadline_at or started + timedelta(seconds=settings.MAX_RUN_SECONDS),
        lease_expires_at=now + LEASE, updated_at=now,
    )
    if changed:
        run.refresh_from_db()
        return run


class LostOwnership(Exception):
    pass


def update_owned(run, **changes):
    changed = WorkflowRun.objects.filter(
        pk=run.pk, status="running", worker_id=run.worker_id, lease_expires_at__gt=timezone.now()
    ).update(updated_at=timezone.now(), **changes)
    if not changed:
        raise LostOwnership()


def check_deadline(run):
    if not run.deadline_at or timezone.now() >= run.deadline_at:
        raise RunError("Execution deadline exceeded.")


def process_node(node, data, run=None, preview=False):
    kind = node["type"]
    if kind == "trigger":
        return data
    if kind == "condition":
        return condition(data)
    if kind == "transform":
        return data["mapping"]
    if kind == "storage":
        return storage(data, run, node["id"], preview)
    if kind == "http":
        return http(data, run)
    if kind == "email":
        return email(data, run)
    if kind == "ai":
        return ai(data, run)
    raise RunError("Unknown action type.")


def prepare(node, outputs, skipped, run):
    if node["type"] == "trigger":
        return run.input_data
    if node["type"] == "condition" and "protected_input" in run.execution_state:
        trigger = next(n["id"] for n in run.version.nodes if n["type"] == "trigger")
        outputs = {**outputs, trigger: protected_input(run)}
    data = resolve(node["config"], outputs, skipped)
    validate_input(data)
    if node["type"] != "condition" and redact(data, run.workflow.webhook_token) != data:
        raise RunError("Sensitive input cannot be passed to this action.")
    try:
        validate_node_config(node["type"], data, (), run.workflow.owner, resolved=True)
    except ValueError as exc:
        raise RunError(str(exc)) from None
    return data


def finish_step(step, now, status, output, error=""):
    step.status = status
    step.output_data = output
    step.error_message = error
    step.finished_at = now
    step.duration_ms = max(0, int((now - step.started_at).total_seconds() * 1000))
    step.save()


def decide_edges(state, edges, node, output, skipped):
    key = node["id"]
    if not skipped and node["type"] == "condition":
        state["condition_results"][key] = output
    for edge in edges:
        if edge["source"] != key:
            continue
        active = not skipped and ("sourceHandle" not in edge or edge["sourceHandle"] == output["branch"])
        state["active_edges" if active else "inactive_edges"].append(edge["id"])


@transaction.atomic
def checkpoint(run, state, node, step, output, skipped):
    key = node["id"]
    # Storage and its successful checkpoint must commit together.
    if not skipped and node["type"] == "storage":
        output = process_node(node, step.input_data, run)
    check_deadline(run)
    validate_input(output)
    safe = redact(output, run.workflow.webhook_token)
    if skipped:
        state["skipped_nodes"].append(key)
    else:
        state["outputs"][key] = safe
        state["completed_nodes"].append(key)
    state["pending_nodes"].remove(key)
    decide_edges(state, run.version.edges, node, safe, skipped)
    finished = timezone.now()
    changes = {"execution_state": state, "executed_steps": len(state["completed_nodes"]),
               "current_node": "", "lease_expires_at": finished + LEASE,
               "error_message": "", "failed_node": ""}
    if not state["pending_nodes"]:
        sources = {edge["source"] for edge in run.version.edges}
        terminals = {k: v for k, v in state["outputs"].items() if k not in sources}
        result = next(iter(terminals.values())) if len(terminals) == 1 else terminals
        changes.update(status="success", finished_at=finished, output_data=result,
                       worker_id="", lease_expires_at=None)
    update_owned(run, **changes)
    if skipped:
        finish_step(step, finished, "skipped", {}, "Skipped because no incoming branch was selected.")
    else:
        finish_step(step, finished, "success", safe)


def read_checkpoint(run, recovering=False):
    """Cross-check saved outputs and routing against the durable attempt history."""
    check_version(run.workflow, run.version, run.trigger_type)
    validate_input(run.input_data)
    expected = initial_state(run)
    nodes = {node["id"]: node for node in run.version.nodes}
    state = run.execution_state
    invalid = RunError("Inconsistent execution checkpoint. Automatic replay stopped.")
    if not isinstance(state, dict):
        raise invalid
    count = state.get("recovery_count", 0)
    if type(count) is not int or not 0 <= count <= settings.MAX_STEP_ATTEMPTS:
        raise invalid
    if run.ai_calls > settings.MAX_AI_CALLS:
        raise RunError("AI call limit exceeded.")
    if run.estimated_cost > Decimal(str(settings.MAX_AI_COST)):
        raise RunError("AI cost allowance exceeded.")
    if "protected_input" in state:
        protected_input(run)
    expected.update(active_edges=[], inactive_edges=[], condition_results={})
    attempts = {}
    active = None
    for step in run.step_runs.order_by("id"):
        key = step.node_id
        if not expected["pending_nodes"] or key != expected["pending_nodes"][0] or active:
            raise invalid
        attempts[key] = attempts.get(key, 0) + 1
        if (step.attempt != attempts[key] or step.node_type != nodes[key]["type"]
                or step.attempt - cycle_start(run, key) > settings.MAX_STEP_ATTEMPTS):
            raise invalid
        if step.status == "running":
            if not recovering or run.current_node != key:
                raise invalid
            active = step
            continue
        if not step.finished_at:
            raise invalid
        if step.status in ("failed", "interrupted"):
            continue
        incoming = [e["id"] for e in run.version.edges if e["target"] == key]
        skipped = bool(incoming) and all(e in expected["inactive_edges"] for e in incoming)
        if step.status != ("skipped" if skipped else "success"):
            raise invalid
        expected["pending_nodes"].pop(0)
        if skipped:
            expected["skipped_nodes"].append(key)
        else:
            expected["completed_nodes"].append(key)
            if step.node_type == "trigger" and step.output_data != run.input_data:
                raise invalid
            expected["outputs"][key] = step.output_data
            if step.node_type == "condition" and step.output_data not in (
                {"result": True, "branch": "true"}, {"result": False, "branch": "false"}
            ):
                raise invalid
        decide_edges(expected, run.version.edges, nodes[key], step.output_data, skipped)
    if not expected["pending_nodes"] or len(expected["completed_nodes"]) != run.executed_steps:
        raise invalid
    for field, value in expected.items():
        if not run.executed_steps and field in ("active_edges", "inactive_edges", "condition_results"):
            state.setdefault(field, value)
        if state.get(field) != value:
            raise invalid
    pending = state["pending_nodes"][0]
    if run.current_node and run.current_node != pending:
        raise invalid
    previous = attempts.get(pending, 0) - int(active is not None)
    if run.current_node and not active and not previous:
        raise invalid
    if state.get("resume") != ([pending, previous] if previous else None):
        raise invalid
    if "manual_retry" in state:
        cycle_start(run, pending)
        name, base = state["manual_retry"]
        if ("temporary_failure" in state or base != settings.MAX_STEP_ATTEMPTS
                or attempts.get(name, 0) < base or not run.step_runs.filter(
                    node_id=name, attempt=base, status="failed").exists()):
            raise invalid
    if previous and not active:
        last = run.step_runs.get(node_id=pending, attempt=previous)
        check_replay(run, nodes[pending], last, manual=run.status == "failed")
    return nodes, state, attempts, active


def retry_reason(run):
    if run.status != "failed":
        return "Only failed runs can be retried."
    state = run.execution_state
    try:
        check_deadline(run)
        if not isinstance(state, dict) or not run.started_at or not run.finished_at:
            return "Missing execution checkpoint or timing."
        if "manual_retry" in state:
            return "The single manual retry cycle has been used."
        if not run.failed_node or state.get("temporary_failure") is not True:
            return ("Only temporary failures can be retried. For configuration changes, "
                    "create and activate a corrected version and start a new run.")
        _, state, attempts, _ = read_checkpoint(run)
        key = run.failed_node
        if (state["pending_nodes"][0] != key or attempts.get(key) != settings.MAX_STEP_ATTEMPTS
                or state["resume"] != [key, attempts[key]]
                or not run.step_runs.filter(node_id=key, attempt=attempts[key], status="failed").exists()):
            return "Invalid retry checkpoint."
        if run.next_attempt_at >= run.deadline_at:
            return "Retry delay exceeds the original deadline."
    except RunError as exc:
        return str(exc)
    except (KeyError, TypeError, ValueError, IndexError):
        return "Invalid execution checkpoint."
    return ""


def record_error(run, node, key, step, exc):
    message = str(exc) if isinstance(exc, RunError) else "Unexpected execution error."
    message = redact(message, run.workflow.webhook_token)
    finished = timezone.now()
    changes = dict(status="failed", failed_node=key, current_node="", finished_at=finished,
                   error_message=message, worker_id="", lease_expires_at=None)
    if step and isinstance(exc, TemporaryError):
        try:
            due = retry_time(run, node, step, exc, finished)
            state = run.execution_state
            state["resume"] = [key, step.attempt]
            changes.update(status="retrying", current_node=key, failed_node="", finished_at=None,
                           next_attempt_at=due, retry_count=run.retry_count + 1, execution_state=state)
        except RunError as reason:
            changes["error_message"] = f"{reason} {message}"
            if step.attempt == settings.MAX_STEP_ATTEMPTS and "manual_retry" not in run.execution_state:
                state = run.execution_state
                state["resume"] = [key, step.attempt]
                state["temporary_failure"] = True
                wait = min(exc.retry_after, settings.MAX_RUN_SECONDS)
                changes.update(execution_state=state, next_attempt_at=finished + timedelta(seconds=wait))
    try:
        with transaction.atomic():
            update_owned(run, **changes)
            if step:
                finish_step(step, finished, "failed", {}, message)
    except LostOwnership:
        return
    return changes["status"]


def execute_run(run):
    if not run or not run.worker_id or run.status != "running":
        return
    step = None
    key = run.current_node
    node = None
    try:
        nodes, state, attempts, _ = read_checkpoint(run)
        for key in list(state["pending_nodes"]):
            step = None
            node = nodes[key]
            run.current_node = key
            attempt = attempts.get(key, 0) + 1
            if attempt - cycle_start(run, key) > settings.MAX_STEP_ATTEMPTS:
                raise RunError("Attempt limit exhausted.")
            check_deadline(run)
            # Topological order guarantees every incoming edge has been decided.
            incoming = [e["id"] for e in run.version.edges if e["target"] == key]
            skipped = bool(incoming) and all(e in state["inactive_edges"] for e in incoming)
            with transaction.atomic():
                update_owned(run, current_node=key, lease_expires_at=timezone.now() + LEASE)
                step = StepRun.objects.create(
                    run=run, node_id=key, node_name=redact(node["name"], run.workflow.webhook_token)[:200],
                    node_type=node["type"], attempt=attempt,
                )
            output = {}
            if not skipped:
                data = prepare(node, state["outputs"], state["skipped_nodes"], run)
                step.input_data = redact(data, run.workflow.webhook_token)
                if node["type"] == "condition" and "protected_input" in state:
                    step.input_data = {"operator": data["operator"], "left": "[REDACTED]"}
                    if "right" in data:
                        step.input_data["right"] = "[REDACTED]"
                with transaction.atomic():
                    update_owned(run, current_node=key)
                    step.save(update_fields=["input_data"])
                check_deadline(run)
                if node["type"] == "trigger":
                    output = process_node(node, data)
                elif node["type"] != "storage":
                    output = process_node(node, data, run)
            try:
                state.pop("resume", None)
                checkpoint(run, state, node, step, output, skipped)
            except OperationalError:
                if node["type"] != "storage":
                    raise
                # The atomic storage write rolled back. Never replay a committed result.
                saved = WorkflowRun.objects.get(pk=run.pk)
                if saved.status != "running" or not run.step_runs.filter(pk=step.pk, status="running").exists():
                    return saved.status
                run.execution_state = saved.execution_state
                raise TemporaryError("Temporary storage database failure.") from None
            step = None
        return "success"
    except LostOwnership:
        return
    except DatabaseError:
        raise
    except Exception as exc:
        return record_error(run, node, key, step, exc)
