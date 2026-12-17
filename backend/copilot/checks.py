"""Checks for generated drafts after normal graph validation."""
import json
import re

from engine.graph import get_topological_order
from engine.schemas import REFERENCE, require
from engine.steps.ai import output_model


def check_intent(prompt, nodes):
    trigger = next(n["config"] for n in nodes if n["type"] == "trigger")
    kind = trigger["trigger_type"]
    if re.search(r"(?i)\b(manually|manual trigger)\b", prompt):
        require(kind == "manual", "Use the requested manual trigger.")
    if re.search(r"(?i)\bon (?:a |an )?webhook\b", prompt):
        require(kind == "webhook", "Use the requested webhook trigger.")
    interval = re.search(r"(?i)\bevery (\d{1,8}) (second|minute|hour|day|week)s?\b", prompt)
    if interval:
        seconds = int(interval[1]) * dict(second=1, minute=60, hour=3600, day=86400,
                                         week=604800)[interval[2].lower()]
        require(kind == "schedule" and trigger.get("interval_seconds") == seconds,
                f"Use schedule with interval_seconds {seconds}.")
    stores = [n["config"]["collection"] for n in nodes if n["type"] == "storage"]
    if re.search(r"(?i)\b(transform|rename|map|convert)\b", prompt) and not re.search(
            r"(?i)\b(save|store|record|insert|write|persist|log|database|storage|collection|archive)\b", prompt):
        require(not stores, "Return the transformation directly. Remove unrequested storage steps.")
    # Check explicit destinations in storage and routing instructions.
    if re.search(r"(?i)\b(save|store|saving|storing|collection)\b", prompt):
        names = re.findall(r"(?i)\b(?:in|into|to) (?:collection )?[\"']?([\w-]+)[\"']?"
                           r"(?=[.,;!?]|$| (?:if|and all|when)\b)", prompt.strip())
        for name in names:
            if name.lower() not in ("storage", "database", "it", "mailpit"):
                require(name in stores, f"Use the exact requested collection '{name}'.")
    if len([n for n in nodes if n["type"] == "condition"]) == 1:
        config = next(n["config"] for n in nodes if n["type"] == "condition")
        for phrase, operator in (("above", "greater_than"), ("below", "less_than"),
                                 ("at least", "greater_than_or_equal"), ("at most", "less_than_or_equal")):
            match = re.search(r"(?i)\b" + phrase + r" (-?\d+(?:\.\d+)?)(?=\s|[.,;]|$)", prompt)
            if match and not re.match(r"\s*(?:seconds?|minutes?|hours?|days?)\b", prompt[match.end():]):
                require(config["operator"] == operator and type(config.get("right")) in (int, float)
                        and config["right"] == float(match[1]),
                        f"Use {operator} with numeric right operand {match[1]}.")
    for method, url in re.findall(r"\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(https?://\S+)", prompt):
        require(any(n["type"] == "http" and n["config"]["method"] == method
                    and n["config"]["url"] == url.rstrip(".,;") for n in nodes),
                f"Keep the requested {method} method and exact URL.")


def check_references(graph):
    nodes = {n["id"]: n for n in graph["nodes"]}
    parents = {k: [] for k in nodes}
    for edge in graph["edges"]:
        parents[edge["target"]].append(edge["source"])
    guaranteed = {}
    for key in get_topological_order(nodes, graph["edges"]):
        common = set.intersection(*(guaranteed[p] for p in parents[key])) if parents[key] else set()
        for match in REFERENCE.finditer(json.dumps(nodes[key]["config"])):
            source, *path = match.group()[2:-2].split(".")
            require(source in common, f"{key}: {source} may be skipped. Use a common ancestor.")
            check_path(nodes, source, path)
        guaranteed[key] = common | {key}


def check_path(nodes, source, path):
    node = nodes[source]
    config = node["config"]
    kind = node["type"]
    if kind == "trigger" and config["trigger_type"] == "webhook":
        return  # Payload shape is known only at delivery.
    if kind == "trigger" and config["trigger_type"] == "manual":
        value = config["sample_data"]
    elif kind == "transform":
        value = config["mapping"]
    else:
        fields = {"condition": ("result", "branch"), "storage": ("saved", "record_id", "collection"),
                  "email": ("sent", "recipient", "subject"), "http": ("status_code", "body"),
                  "trigger": ("scheduled_for", "trigger_type")}
        names = output_model(config).model_fields if kind == "ai" else fields[kind]
        require(path[0] in names, f"{source} outputs only {list(names)} directly.")
        require(len(path) == 1 or (kind == "http" and path[0] == "body"),
                f"{source}.{path[0]} has no nested fields.")
        return
    for index, field in enumerate(path):
        if isinstance(value, dict):
            require(field in value, f"{source} outputs only {list(value)[:20]} at this level.")
            value = value[field]
        elif isinstance(value, list):
            require(field.isdigit() and len(field) < 10 and int(field) < len(value),
                    f"Choose an existing list index on {source}.")
            value = value[int(field)]
        elif kind == "transform" and isinstance(value, str) and REFERENCE.fullmatch(value):
            upstream, *prefix = value[2:-2].split(".")
            return check_path(nodes, upstream, prefix + path[index:])
        else:
            raise ValueError(f"{source}: cannot read {field} from a scalar.")
