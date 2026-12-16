from datetime import timedelta

from django.conf import settings

from executions.services import RunError
from .steps.ai import plan_request


def cycle_start(run, key):
    manual = run.execution_state.get("manual_retry")
    if "manual_retry" not in run.execution_state:
        return 0
    if (not isinstance(manual, list) or len(manual) != 2 or not isinstance(manual[0], str)
            or type(manual[1]) is not int
            or not 1 <= manual[1] <= settings.MAX_STEP_ATTEMPTS):
        raise RunError("Invalid manual retry checkpoint.")
    return manual[1] if manual[0] == key else 0


def check_replay(run, node, step, manual=False):
    """Shared safety checks for transient errors and abandoned attempts."""
    kind = node["type"]
    if kind == "http" and node["config"]["method"] not in ("GET", "HEAD", "OPTIONS"):
        method = node["config"]["method"]
        raise RunError(f"HTTP {method} may already have completed externally. "
                       "Automatic replay blocked to prevent duplicate effects.")
    if kind == "email":
        raise RunError("Email submission is uncertain. Automatic resend blocked to prevent duplicates.")
    if not manual and step.attempt - cycle_start(run, step.node_id) >= settings.MAX_STEP_ATTEMPTS:
        raise RunError(f"Attempt limit exhausted after {step.attempt} attempts.")
    if kind == "ai":
        if not step.input_data or not run.ai_calls or not run.estimated_cost:
            raise RunError("Cannot verify the previous AI reservation.")
        plan_request(step.input_data, run)


def retry_time(run, node, step, error, now):
    check_replay(run, node, step)
    delay = max(2 ** min(32, step.attempt - cycle_start(run, step.node_id)), error.retry_after)
    if delay >= (run.deadline_at - now).total_seconds():
        raise RunError("Insufficient time for another attempt before the execution deadline.")
    return now + timedelta(seconds=delay)
