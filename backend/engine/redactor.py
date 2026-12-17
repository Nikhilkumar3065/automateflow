import base64
import re
from urllib.parse import quote, quote_plus, unquote

from django.conf import settings


MASK = "[REDACTED]"


def owner_secrets(owner):
    from executions.services import RunError
    values = []
    try:
        # A metadata-only row has no value to mask. HTTP authentication still
        # requires a decryptable, populated credential at dispatch.
        for credential in owner.credentials.exclude(encrypted_data=""):
            data = credential.get_secret()
            if credential.credential_type == "basic_auth":
                pair = data["username"] + ":" + data["password"]
                values.extend([pair, base64.b64encode(pair.encode()).decode()])
            values.extend(v for k, v in data.items() if k != "username")
    except Exception:
        raise RunError("Cannot safely mask credentials.") from None
    return values


def run_redact(run, value):
    if not hasattr(run, "_mask_values"):
        run._mask_values = owner_secrets(run.workflow.owner)
    return redact(value, run.workflow.webhook_token, run._mask_values)


def mask_known(value, secrets):
    for secret in secrets:
        if secret:
            encoded = base64.b64encode(secret.encode()).decode()
            for form in (secret, quote(secret, safe=""), quote_plus(secret), encoded,
                         encoded.rstrip("="), base64.urlsafe_b64encode(secret.encode()).decode().rstrip("=")):
                value = value.replace(form, MASK)
    return value


def redact(value, token="", secrets=()):
    """Mask recognized fields and common inline credentials before storage or display."""
    if isinstance(value, dict):
        from .schemas import sensitive
        return {
            redact(key, token, secrets): MASK if sensitive(key) else redact(item, token, secrets)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item, token, secrets) for item in value]
    if isinstance(value, str):
        value = mask_known(value, secrets)
        if token:
            value = re.sub(re.escape(str(token)), MASK, value, flags=re.I)
        configured = (settings.SECRET_KEY, settings.FERNET_KEY, settings.GEMINI_API_KEY,
                      settings.DATABASES["default"].get("PASSWORD"))
        value = mask_known(value, configured)
        if "%" in value and unquote(value) != value:
            decoded = unquote(value)
            if mask_known(decoded, (*configured, *secrets)) != decoded:
                return MASK
            if re.search(r"(?i)(password|passwd|pwd|token|authorization|auth|cookie|signature|api[_-]?key|secret)\s*[:=]|://[^/\s]+@|/api/webhooks/|\b(bearer|basic)\s+", decoded):
                return MASK
        value = re.sub(r"(?i)([a-z][\w+.-]*://)[^/\s]+@", r"\1" + MASK + "@", value)
        value = re.sub(r"(?i)/api/webhooks/[^\s?]+", "/api/webhooks/" + MASK, value)
        value = re.sub(r"(?i)\b(bearer|basic|token)\s+(?!limit\b)\S+", MASK, value)
        return re.sub(r"""(?i)\b(password|passwd|pwd|encrypted[_-]?data|database[_-]?url|api[_-]?key|authorization|auth|cookie|signature|[\w-]*token|[\w-]*secret)["']?\s*[:=].*""",
                      MASK, value)
    return value


def hide_webhook_path(record):
    # Django's development server logs the full request line even for a 202.
    message = record.getMessage()
    if "/api/webhooks/" in unquote(message).lower():
        record.msg = "Webhook request (path withheld)"
        record.args = ()
        record.exc_info = None
        record.exc_text = None
    else:
        record.msg = redact(message)
        record.args = ()
        record.exc_info = None
        record.exc_text = None
    return True
