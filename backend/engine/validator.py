import json
import re

from django.conf import settings

from .graph import get_topological_order
from .schemas import FIELDS, is_text, require, validate_node_config


def valid_id(value):
    return isinstance(value, str) and re.fullmatch("[A-Za-z0-9_-]{1,100}", value)


def validate_nodes(nodes):
    require(isinstance(nodes, list), "Nodes must be a list.")
    require(len(nodes) <= settings.MAX_WORKFLOW_NODES,
            f"Use at most {settings.MAX_WORKFLOW_NODES} nodes.")
    indexed = {}
    triggers = []
    for node in nodes:
        require(isinstance(node, dict) and valid_id(node.get("id")), "Invalid node or node ID.")
        key = node["id"]
        require(key not in indexed, f"Duplicate node ID {key}.")
        require(set(node) <= {"id", "name", "type", "position", "config"},
                f"Node {key} has unsupported properties.")
        require(is_text(node.get("name")) and len(node["name"]) <= 200,
                f"Node {key} needs a name of up to 200 characters.")
        kind = node.get("type")
        require(isinstance(kind, str) and kind in FIELDS, f"Unsupported type on node {key}.")
        if "position" in node:
            pos = node["position"]
            require(isinstance(pos, dict) and set(pos) == {"x", "y"}
                    and all(type(v) in (float, int) for v in pos.values()),
                    f"Node {key} needs numeric x and y coordinates.")
        indexed[key] = node
        if kind == "trigger":
            triggers.append(key)
    require(len(triggers) == 1, "Workflow must contain exactly one trigger node.")
    return indexed, triggers[0]


def validate_edges(edges, nodes, trigger):
    require(isinstance(edges, list), "Edges must be a list.")
    ids = set()
    parents = {key: set() for key in nodes}
    branches = {key: set() for key in nodes}
    for edge in edges:
        require(isinstance(edge, dict) and valid_id(edge.get("id")), "Invalid edge or edge ID.")
        key = edge["id"]
        require(key not in ids, f"Duplicate edge ID {key}.")
        ids.add(key)
        require(set(edge) <= {"id", "source", "target", "sourceHandle"},
                f"Unsupported property on edge {key}.")
        source, target = edge.get("source"), edge.get("target")
        require(valid_id(source) and valid_id(target) and source in nodes and target in nodes,
                f"Edge {key} references a missing node.")
        require(source != target, f"Edge {key} connects a node to itself.")
        require(target != trigger, "Trigger cannot have incoming connections.")
        require(source not in parents[target], f"Duplicate connection on edge {key}.")
        parents[target].add(source)
        handle = edge.get("sourceHandle")
        if nodes[source]["type"] == "condition":
            require(handle in ("true", "false"), f"Edge {key} requires a true or false sourceHandle.")
            require(handle not in branches[source], f"Duplicate branch on node {source}.")
        else:
            require("sourceHandle" not in edge, f"Unexpected sourceHandle on edge {key}.")
        branches[source].add(handle)

    order = get_topological_order(nodes, edges)
    for key, node in nodes.items():
        if node["type"] == "condition":
            require(len(branches[key]) == 2, f"Condition {key} needs true and false branches.")
        else:
            count = sum(edge["source"] == key for edge in edges)
            require(count <= 1, f"Only conditions can branch. Check node {key}.")
    return order, parents


def validate_workflow(definition, owner=None):
    """Return safe, user-facing errors. Stop at the first invalid dependency."""
    try:
        raw = json.dumps(definition, allow_nan=False, ensure_ascii=False).encode()
    except (ValueError, TypeError, RecursionError):
        return ["Invalid JSON values or nesting."]
    try:
        require(len(raw) <= 256 * 1024 and b"\\u0000" not in raw,
                "Use at most 256 KB of JSON without null characters.")
        require(isinstance(definition, dict) and "nodes" in definition and "edges" in definition,
                "Provide an object with nodes and edges.")
        if owner is not None:
            from .redactor import owner_secrets, mask_known
            from executions.services import RunError
            try:
                secrets = owner_secrets(owner)
            except RunError as exc:
                return [str(exc)]
            text = raw.decode()
            require(mask_known(text, secrets) == text, "Use saved credentials instead of inline secrets.")
        require(set(definition) <= {"nodes", "edges", "name", "description", "change_summary"},
                "Unexpected workflow property.")
        for field, limit in (("name", 200), ("description", 4000), ("change_summary", 500)):
            if field in definition:
                value = definition[field]
                require(isinstance(value, str) and len(value) <= limit,
                        f"Use up to {limit} characters for {field}.")
        if "name" in definition:
            require(is_text(definition["name"]), "Provide a workflow name.")
        nodes, trigger = validate_nodes(definition["nodes"])
        order, parents = validate_edges(definition["edges"], nodes, trigger)
        ancestors = {}
        for key in order:
            upstream = parents[key].copy()
            for parent in parents[key]:
                upstream.update(ancestors[parent])
            require(key == trigger or trigger in upstream, f"Node {key} is unreachable from trigger.")
            ancestors[key] = upstream
            node = nodes[key]
            try:
                validate_node_config(node["type"], node.get("config"), upstream, owner)
            except ValueError as error:
                return [f"Node {key}: {error}"]
    except ValueError as error:
        return [str(error)]
    return []
