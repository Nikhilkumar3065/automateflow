import json
from copy import deepcopy

from executions.services import MAX_INPUT, RunError
from .redactor import MASK
from .schemas import REFERENCE


def resolve(value, outputs, skipped=()):
    """Only interpret templates from the original configuration."""
    remaining = MAX_INPUT

    def lookup(match):
        nonlocal remaining
        path = match.group()[2:-2].split(".")
        if path[0] in skipped:
            raise RunError(f"Node {path[0]} was skipped. Its output is unavailable.")
        item = outputs
        for key in path:
            if isinstance(item, dict) and key in item:
                item = item[key]
            elif isinstance(item, list) and key.isdigit() and len(key) < 10 and int(key) < len(item):
                item = item[int(key)]
            else:
                raise RunError("Missing data reference: " + match.group()[:200])
        encoded = json.dumps(item, ensure_ascii=False)
        remaining -= len(encoded.encode())
        if remaining < 0:
            raise RunError("Mapped inputs exceed 256 KiB.")
        if MASK in encoded:
            raise RunError("Sensitive data is unavailable for mapping.")
        return deepcopy(item)

    def interpolate(match):
        item = lookup(match)
        if isinstance(item, (list, dict)):
            raise RunError("Objects and lists require a standalone reference.")
        return item if isinstance(item, str) else json.dumps(item)

    def visit(item):
        if isinstance(item, dict):
            return {k: visit(v) for k, v in item.items()}
        if isinstance(item, list):
            return [visit(v) for v in item]
        if not isinstance(item, str):
            return item
        rest = REFERENCE.sub("", item)
        if "{{" in rest or "}}" in rest or "{{{" in item or "}}}" in item:
            raise RunError("Invalid reference format.")
        match = REFERENCE.fullmatch(item)
        return lookup(match) if match else REFERENCE.sub(interpolate, item)

    return visit(value)
