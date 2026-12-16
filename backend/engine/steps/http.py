import base64
from contextlib import closing
from datetime import timedelta
import ipaddress
import json
import socket
from urllib.parse import urlsplit, urlunsplit

import requests
from django.conf import settings
from django.utils import timezone
from django.utils.http import parse_http_date_safe

from credentials.models import Credential
from executions.services import RunError, TemporaryError, MAX_INPUT
from engine.redactor import redact, mask_known
from engine.schemas import sensitive
from .actions import remaining


def destination(url):
    parts = urlsplit(url)
    host = parts.hostname
    if parts.scheme not in ("http", "https") or not host or parts.username is not None or "%" in host:
        raise RunError("Invalid HTTP destination.")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    local = host == "127.0.0.1" and url == getattr(settings, "HTTP_TEST_URL", None)
    if settings.RELIABILITY_DEMO and url in (
        "http://127.0.0.1:8998/retry", "http://127.0.0.1:8998/fail",
        "http://127.0.0.1:8998/slow", "http://127.0.0.1:8998/write",
    ):
        local = True
    addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    for row in addresses:
        ip = ipaddress.ip_address(row[4][0])
        if not local and (not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback
                          or ip.is_link_local or ip.is_private or str(ip) == "168.63.129.16"
                          or ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo
                                                  or ip in ipaddress.ip_network("64:ff9b::/96"))):
            raise RunError("HTTP destination is not allowed.")
    # Connect to the checked address. Preserve the original host for TLS and routing.
    ip = addresses[0][4][0]
    authority = f"[{ip}]" if ":" in ip else ip
    return parts, urlunsplit(parts._replace(netloc=f"{authority}:{port}"))


def credentials(pk, owner):
    try:
        item = Credential.objects.get(pk=pk, owner=owner)
        data = item.get_secret()
        if item.credential_type == "basic_auth":
            raw = data["username"] + ":" + data["password"]
            encoded = base64.b64encode(raw.encode()).decode()
            return {"Authorization": "Basic " + encoded}, [encoded, data["password"], data["username"]]
        if item.credential_type == "bearer_token":
            return {"Authorization": "Bearer " + data["token"]}, [data["token"]]
        if item.credential_type == "api_key":
            return {"X-API-Key": data["api_key"]}, [data["api_key"]]
    except Exception:
        pass
    raise RunError("HTTP credential unavailable or invalid.")


def retry_after(value):
    if not value or len(value) > 64:
        return 0
    if value.isascii() and value.isdigit():
        return int(value)
    timestamp = parse_http_date_safe(value)
    return max(0, timestamp - timezone.now().timestamp()) if timestamp else 0


def http(config, run):
    seconds = remaining(run, min(config.get("timeout", settings.MAX_HTTP_TIMEOUT), settings.MAX_HTTP_TIMEOUT))
    deadline = timezone.now() + timedelta(seconds=seconds)
    headers = dict(config.get("headers", {}))
    for key in headers:
        if sensitive(key) or key.lower() in ("host", "connection", "transfer-encoding", "content-length",
                                             "accept-encoding", "upgrade", "proxy-connection"):
            raise RunError("Unsafe HTTP header.")
    try:
        parts, url = destination(config["url"])
        # An outbound key stays stable across attempts. It does not authorize a replay.
        if getattr(run, "current_node", ""):
            for name in list(headers):
                if name.lower() == "idempotency-key":
                    headers[name] = f"{run.pk}-{run.current_node}"
        headers.update({"Host": parts.netloc, "Accept-Encoding": "identity"})
        secrets = []
        if "credential_id" in config:
            if parts.port == 8998 and parts.hostname == "127.0.0.1":
                raise RunError("Demo destinations do not accept credentials.")
            if parts.scheme != "https" and parts.hostname != "127.0.0.1":
                raise RunError("Authenticated requests require HTTPS.")
            auth, secrets = credentials(config["credential_id"], run.workflow.owner)
            headers.update(auth)
        body = config.get("body")
        payload = {"data": body} if isinstance(body, str) else {"json": body}
        request = requests.Request(config["method"], url, headers=headers, **payload).prepare()
        # Direct adapter calls disable environment proxies, netrc and redirect following.
        with closing(requests.adapters.HTTPAdapter(max_retries=0)) as adapter:
            if parts.scheme == "https":
                adapter.init_poolmanager(1, 1, server_hostname=parts.hostname, assert_hostname=parts.hostname)
            timeout = remaining(run, (deadline - timezone.now()).total_seconds())
            with adapter.send(request, stream=True, timeout=timeout, verify=True, proxies={}) as response:
                if response.status_code in (408, 429, 500, 502, 503, 504):
                    raise TemporaryError(f"HTTP {response.status_code}.",
                                         retry_after(response.headers.get("Retry-After")))
                if not 200 <= response.status_code < 300:
                    raise RunError(f"HTTP request returned status {response.status_code}. Redirects are disabled.")
                if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                    raise RunError("Compressed HTTP responses are not supported.")
                content = bytearray()
                for chunk in response.iter_content(8192):
                    if timezone.now() >= min(deadline, run.deadline_at):
                        raise TemporaryError("HTTP deadline exceeded.")
                    content.extend(chunk)
                    if len(content) > MAX_INPUT:
                        raise RunError("HTTP response exceeds 256 KiB.")
                if timezone.now() >= deadline:
                    raise TemporaryError("HTTP deadline exceeded.")
                text = content.decode("utf-8", errors="replace")
                text = mask_known(text, secrets)
                try:
                    result = json.loads(text) if text else None
                except ValueError:
                    result = text
                return {"status_code": response.status_code,
                        "body": redact(result, run.workflow.webhook_token, secrets)}
    except requests.exceptions.SSLError:
        raise RunError("HTTP certificate or TLS validation failed.") from None
    except (requests.Timeout, TimeoutError):
        raise TemporaryError("HTTP request timed out.") from None
    except (requests.ConnectionError, requests.exceptions.ChunkedEncodingError, ConnectionError):
        raise TemporaryError("HTTP connection failed.") from None
    except socket.gaierror as exc:
        if exc.errno == socket.EAI_AGAIN:
            raise TemporaryError("Temporary DNS failure.") from None
        raise RunError("HTTP destination could not be resolved.") from None
    except (OSError, requests.RequestException, ValueError, IndexError, RecursionError):
        raise RunError("HTTP connection or response failed.") from None
