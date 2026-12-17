"""Recheck the pinned evidence both at proposal time and on acceptance."""
import re
from copy import deepcopy
from difflib import get_close_matches

from engine.data_mapper import resolve
from engine.schemas import REFERENCE, require, validate_node_config
from engine.steps.actions import condition
from engine.validator import validate_workflow

FIELDS = {"storage": ("data",), "transform": ("mapping",), "ai": ("input",),
          "condition": ("left", "right"), "http": ("body",)}
TYPE_ERRORS = ("Cannot compare different types.", "Unsupported operator or incompatible comparison types.")


def numeric_operand(node, outputs):
    if node["type"] != "condition":
        return
    config = node["config"]
    for field, other in (("left", "right"), ("right", "left")):
        value = config.get(field)
        if isinstance(value, str) and re.fullmatch(r"-?(?:0|[1-9]\d{0,14})", value):
            if type(resolve(config.get(other), outputs)) in (int, float):
                return field


def observed(run):
    return {s.node_id: s.output_data for s in run.step_runs.filter(status="success")}


def check_field(original, replacement, outputs, kind, source_type):
    old, new = REFERENCE.fullmatch(original), REFERENCE.fullmatch(replacement)
    require(old and new and old[1] == new[1] and original != replacement,
            "Choose an observed field from the same node.")
    path = original[2:-2].split(".")
    updated = replacement[2:-2].split(".")
    resolve(replacement, outputs)
    if source_type == "http" and updated == [path[0], "body", *path[1:]]:
        require(path[1] not in outputs[path[0]], "Keep existing HTTP output fields.")
        return
    if len(path) > 2 and path[1] == "output" and updated == [path[0], *path[2:]]:
        require("output" not in outputs[path[0]], "Cannot remove an existing output field.")
        return
    require(path[:-1] == updated[:-1], "Keep the source and parent path unchanged.")
    parent = outputs[path[0]] if len(path) == 2 else resolve("{{" + ".".join(path[:-1]) + "}}", outputs)
    require(isinstance(parent, dict) and path[-1] not in parent, "Expected a missing field.")
    choices = list(parent)
    if len(choices) > 1 or kind not in ("transform", "storage"):
        choices = get_close_matches(path[-1], choices, n=2, cutoff=0.75)
    require(choices == [updated[-1]], "Ambiguous mapping. Select the intended field manually.")


def patch(run, original, replacement, user):
    require(run.status == "failed" and not run.execution_state.get("temporary_failure")
            and run.version.workflow_id == run.workflow_id and run.workflow.owner_id == user.pk,
            "Review the failed version and owner.")
    graph = deepcopy({"nodes": run.version.nodes, "edges": run.version.edges})
    node = next((n for n in graph["nodes"] if n["id"] == run.failed_node), None)
    require(node and node["type"] in FIELDS, "Unsupported repair. Review the failed step manually.")
    config = node["config"]
    before = deepcopy(config)
    kind = node["type"]
    outputs = observed(run)
    if run.error_message in TYPE_ERRORS:
        require(original in ("left", "right") and replacement == "integer"
                and numeric_operand(node, outputs) == original, "No confirmed integer operand.")
        config[original] = int(config[original])
    else:
        require(run.error_message == "Missing data reference: " + original,
                "Only confirmed missing references can be repaired.")
        require(kind != "http" or (config["method"] == "GET" and "credential_id" not in config),
                "Review HTTP credentials and writes manually.")
        source = original[2:].split(".")[0]
        source_type = next((n["type"] for n in graph["nodes"] if n["id"] == source), None)
        check_field(original, replacement, outputs, kind, source_type)

        def replace(value):
            if isinstance(value, dict):
                return {k: replace(v) for k, v in value.items()}
            if isinstance(value, list):
                return [replace(v) for v in value]
            return value.replace(original, replacement) if isinstance(value, str) else value

        for field in FIELDS[kind]:
            if field in config:
                config[field] = replace(config[field])
        require(config != before, "Review the destination and configuration manually.")
    errors = validate_workflow(graph, user)
    if errors:
        raise ValueError(errors[0])
    resolved = resolve(config, outputs)
    validate_node_config(kind, resolved, (), user, resolved=True)
    if kind == "condition":
        condition(resolved)
    return graph, dict(node=node["id"], before=before, after=config,
                       connections_changed=False, validation="Valid")
