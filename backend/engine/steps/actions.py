import json
import re
from operator import gt, ge, lt, le

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import get_connection, send_mail
from django.core.validators import validate_email
from django.utils import timezone

from executions.models import StoredRecord
from executions.services import RunError, validate_input
from engine.redactor import redact


def remaining(run, limit):
    seconds = min(limit, (run.deadline_at - timezone.now()).total_seconds())
    if seconds <= 0:
        raise RunError("Execution deadline exceeded.")
    return seconds


def email(config, run):
    if settings.EMAIL_HOST != "127.0.0.1" or settings.EMAIL_PORT != 1025:
        raise RunError("Only local Mailpit on 127.0.0.1 port 1025 is allowed.")
    to, subject = config["to"], config["subject"]
    if any(c in to + subject for c in "\r\n"):
        raise RunError("Invalid email headers.")
    try:
        validate_email(to)
    except ValidationError:
        raise RunError("Invalid recipient address.") from None
    timeout = remaining(run, min(10, settings.EMAIL_TIMEOUT))
    try:
        connection = get_connection("django.core.mail.backends.smtp.EmailBackend",
                                    host="127.0.0.1", port=1025, timeout=timeout)
        count = send_mail(subject, config["body"], settings.DEFAULT_FROM_EMAIL, [to], connection=connection)
    except Exception:
        raise RunError("Mailpit submission failed. Delivery is uncertain, so automatic resend was blocked.") from None
    if count != 1:
        raise RunError("Mailpit did not accept the message.")
    return {"sent": True, "recipient": to, "subject": subject}


def storage(config, run, key, preview):
    name = config["collection"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", name):
        raise RunError("Use a collection name with letters, digits, underscores or hyphens.")
    data = config["data"]
    validate_input(data)
    if redact(data, run.workflow.webhook_token) != data:
        raise RunError("Sensitive data cannot be stored.")
    if preview:
        return {"preview": True, "saved": False, "collection": name, "data": data}
    record, created = StoredRecord.objects.get_or_create(
        run=run, node_id=key, defaults={"workflow": run.workflow, "collection": name, "data": data}
    )
    if not created and (record.collection != name or record.workflow_id != run.workflow_id
                        or json.dumps(record.data, sort_keys=True) != json.dumps(data, sort_keys=True)):
        raise RunError("An existing record conflicts with this step.")
    return {"saved": True, "record_id": record.pk, "collection": name}


def condition(config):
    left, right = config["left"], config.get("right")
    op = config["operator"]
    ordered = {"greater_than": gt, "less_than": lt, "greater_than_or_equal": ge, "less_than_or_equal": le}
    numeric = type(left) in (int, float) and type(right) in (int, float)
    if op in ("is_empty", "is_not_empty"):
        result = left is None or left == "" or left == [] or left == {}
        if op == "is_not_empty":
            result = not result
    elif op in ("contains", "not_contains"):
        if isinstance(left, list):
            result = any(type(v) is type(right) and v == right for v in left)
        elif isinstance(left, str) and isinstance(right, str):
            result = right in left
        else:
            raise RunError("Contains requires a list or two strings.")
        if op == "not_contains":
            result = not result
    elif op in ("equals", "not_equals"):
        if not numeric and type(left) is not type(right) and None not in (left, right):
            raise RunError("Cannot compare different types.")
        result = left == right
        if op == "not_equals":
            result = not result
    elif op in ordered and (numeric or isinstance(left, str) and isinstance(right, str)):
        result = ordered[op](left, right)
    else:
        raise RunError("Unsupported operator or incompatible comparison types.")
    return {"result": result, "branch": "true" if result else "false"}
