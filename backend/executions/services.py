import json

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

from django.utils.crypto import salted_hmac

from engine.graph import get_topological_order
from engine.redactor import redact
from engine.validator import validate_workflow
from .models import WorkflowRun

MAX_INPUT = 256 * 1024
OMITTED = object()


class RunError(Exception):
    """Only use fixed, safe messages for errors shown to the user."""


class TemporaryError(RunError):
    def __init__(self, message, retry_after=0):
        super().__init__(message)
        self.retry_after = retry_after


def trigger_config(version):
    return next(node["config"] for node in version.nodes if node["type"] == "trigger")


def check_version(flow, version, kind):
    if not version or version.workflow_id != flow.pk:
        raise RunError("The selected version does not belong to this workflow.")
    if validate_workflow({"nodes": version.nodes, "edges": version.edges}, flow.owner):
        raise RunError("Invalid workflow definition. Validate the saved version.")
    config = trigger_config(version)
    if config["trigger_type"] != kind:
        raise RunError("The selected version uses a different trigger.")
    return config


def validate_input(data):
    if not isinstance(data, dict):
        raise RunError("Input must be a JSON object.")
    try:
        raw = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
    except (ValueError, TypeError, RecursionError):
        raise RunError("Invalid JSON input.") from None
    if len(raw) > MAX_INPUT or b"\\u0000" in raw:
        raise RunError("Use up to 256 KiB of JSON without null characters.")
    pending = [(data, 0)]
    while pending:
        item, depth = pending.pop()
        if depth > 20:
            raise RunError("Input is nested too deeply.")
        if isinstance(item, (dict, list)):
            values = item.values() if isinstance(item, dict) else item
            pending.extend((child, depth + 1) for child in values)


def initial_state(run):
    # Bind acceptance to this run and pinned version. Clients cannot set this marker.
    identity = f"{run.pk}:{run.workflow_id}:{run.version_id}:{run.trigger_type}"
    order = get_topological_order([n["id"] for n in run.version.nodes], run.version.edges)
    return {
        "acceptance": salted_hmac("workflow.run", identity, algorithm="sha256").hexdigest(),
        "completed_nodes": [], "pending_nodes": order, "skipped_nodes": [], "outputs": {},
    }


def queue_run(flow, kind, data=OMITTED, scheduled_for=None):
    """Call inside a transaction after locking the workflow row."""
    if not flow.is_active or not flow.active_version_id:
        raise RunError("Activate a workflow version first.")
    version = flow.active_version
    config = check_version(flow, version, kind)
    if data is OMITTED:
        data = config.get("sample_data")
    validate_input(data)
    run = WorkflowRun(workflow=flow, version=version, trigger_type=kind,
                      input_data=redact(data, flow.webhook_token), scheduled_for=scheduled_for)
    run.execution_state = initial_state(run)
    if data != run.input_data:
        try:
            raw = json.dumps([str(run.pk), data]).encode()
            run.execution_state["protected_input"] = Fernet(settings.FERNET_KEY).encrypt(raw).decode()
        except (ValueError, TypeError):
            raise RunError("Protected input encryption unavailable.") from None
    run.save(force_insert=True)
    return run


def protected_input(run):
    """Open trigger data only for local comparisons. Never return it in history."""
    try:
        raw = Fernet(settings.FERNET_KEY).decrypt(run.execution_state["protected_input"].encode())
        identity, data = json.loads(raw)
        if identity == str(run.pk) and redact(data, run.workflow.webhook_token) == run.input_data:
            return data
    except (InvalidToken, ValueError, TypeError, AttributeError):
        pass
    raise RunError("Cannot verify encrypted execution input. Check the encryption key.")
