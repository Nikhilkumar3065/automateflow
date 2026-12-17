import re
from urllib.parse import parse_qsl, unquote, urlsplit

from django.conf import settings

from credentials.models import Credential


OPERATORS = (
    "equals", "not_equals", "greater_than", "less_than",
    "greater_than_or_equal", "less_than_or_equal", "contains",
    "not_contains", "is_empty", "is_not_empty",
)
FIELDS = {
    "trigger": ("trigger_type",),
    "http": ("method", "url"),
    "email": ("to", "subject", "body"),
    "storage": ("collection", "data"),
    "condition": ("left", "operator"),
    "transform": ("mapping",),
    "ai": ("operation", "input"),
}
REFERENCE = re.compile(r"{{([a-zA-Z0-9_-]+)(?:\.[a-zA-Z0-9_-]+)+}}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 16000


def sensitive(key):
    key = re.sub("[^a-z0-9]", "", key.lower())
    return key in ("key", "auth", "pwd", "passwd", "xauth", "subscriptionkey", "encrypteddata", "databaseurl", "credentials", "credentialplaintext", "fernetkey") or key.endswith(
        ("apikey", "password", "secret", "authorization", "token", "cookie", "accesskey",
         "privatekey", "secretkey", "authkey", "signature")
    )


def check_values(value, upstream, depth=0):
    """Check nested objects too, including request bodies and sample data."""
    require(depth <= 20, "Configuration is nested too deeply.")
    if isinstance(value, dict):
        for key, item in value.items():
            require(is_text(key) and len(key) <= 200 and "{{" not in key and "}}" not in key,
                    "Use short, literal field names.")
            require(not sensitive(key), "Use credential_id for authentication.")
            check_values(item, upstream, depth + 1)
    elif isinstance(value, list):
        for item in value:
            check_values(item, upstream, depth + 1)
    elif isinstance(value, str):
        from .redactor import redact
        require(redact(value) == value, "Use credential_id for authentication.")
        require(len(value) <= 16000, "Configuration text is too long.")
        require(not re.search(r"""(?i)\bbearer\s+\S+|^basic\s+[a-z0-9+/]{8,}={0,2}$|(?:api[_-]?key|password|token|secret|authorization)["']?\s*[:=]""", value),
                "Use credential_id for authentication.")
        for match in REFERENCE.finditer(value):
            require(match.group(1) in upstream, "Reference must point to an upstream node.")
        rest = REFERENCE.sub("", value)
        require("{{" not in rest and "}}" not in rest and "{{{" not in value and "}}}" not in value,
                "Use references like {{node_1.message}}.")


def validate_http(config, owner, resolved=False):
    require(config["method"] in ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"),
            "Unsupported HTTP method.")
    try:
        dynamic = not resolved and REFERENCE.fullmatch(config["url"])
        url = urlsplit("https://example.invalid" if dynamic else config["url"])
        port = url.port
    except ValueError:
        raise ValueError("Invalid HTTP URL.") from None
    require(url.scheme in ("http", "https") and url.hostname and port != 0
            and not re.search(r"[\s\\]", config["url"]), "Provide an HTTP or HTTPS URL.")
    require("@" not in unquote(url.netloc) and not url.fragment
            and not any(sensitive(key) for key, _ in parse_qsl(url.query)),
            "Keep credentials out of URLs.")
    headers = config.get("headers", {})
    require(isinstance(headers, dict) and all(is_text(v) and "\n" not in v and "\r" not in v
            and re.fullmatch("[a-zA-Z0-9_-]+", k) for k, v in headers.items()),
            "Headers must be an object of text values.")
    require(isinstance(config.get("body", {}), (dict, list, str)), "Invalid HTTP body.")
    timeout = config.get("timeout", settings.MAX_HTTP_TIMEOUT)
    require(type(timeout) is int and 1 <= timeout <= settings.MAX_HTTP_TIMEOUT,
            f"Timeout must be between 1 and {settings.MAX_HTTP_TIMEOUT} seconds.")
    if "credential_id" in config:
        require(not dynamic and "{{" not in url.netloc, "Authenticated HTTP requires a fixed host.")
        pk = config["credential_id"]
        require(type(pk) is int and 0 < pk < 2**63 and owner is not None
                and Credential.objects.filter(owner=owner, pk=pk).exists(),
                "Credential is unavailable.")


def validate_node_config(kind, config, upstream, owner, resolved=False):
    require(isinstance(config, dict), "Config must be an object.")
    if not resolved:
        check_values(config, upstream)
    required = list(FIELDS[kind])
    optional = []
    if kind == "trigger":
        trigger = config.get("trigger_type")
        require(trigger in ("manual", "webhook", "schedule"), "Invalid trigger_type.")
        if trigger == "manual":
            required.append("sample_data")
        if trigger == "schedule":
            interval = config.get("interval_seconds")
            require(type(interval) is int and 1 <= interval <= 31536000,
                    "interval_seconds must be an integer from 1 to 31536000.")
            required.append("interval_seconds")
        if trigger != "manual":
            require(set(config) <= set(required),
                    f"{trigger} trigger accepts only {', '.join(required)}. Remove other fields.")
    elif kind == "http":
        optional = ["headers", "body", "timeout", "credential_id"]
    elif kind == "condition":
        operator = config.get("operator")
        require(operator in OPERATORS, "Invalid condition operator.")
        if operator not in ("is_empty", "is_not_empty"):
            required.append("right")
    elif kind == "ai":
        operation = config.get("operation")
        require(operation in ("classify", "extract", "summarize", "write"), "Invalid AI operation.")
        optional = ["instructions", "output_schema"]
        if operation == "classify":
            required.append("categories")
        if operation == "extract":
            required.append("fields")
        if operation == "write":
            required.append("instructions")

    require(set(config) <= set(required + optional), "Unsupported configuration field.")
    for field in required:
        require(field in config, f"Missing {field}.")
    for field, value in config.items():
        if field in ("sample_data", "mapping", "data", "output_schema"):
            require(isinstance(value, dict), f"{field} must be an object.")
        elif field in ("fields", "categories"):
            require(isinstance(value, list) and value and all(is_text(v) for v in value),
                    f"{field} must be a nonempty list of strings.")
        elif field in ("left", "right"):
            require(not isinstance(value, dict) or resolved, f"{field} must be a scalar or list.")
        elif field not in ("interval_seconds", "headers", "timeout", "credential_id") and not (
            kind == "http" and field == "body"
        ):
            require(is_text(value), f"{field} must be nonempty text.")
    if kind == "http":
        validate_http(config, owner, resolved)
