from django.db import transaction
from django.db.models import Max
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from engine.validator import validate_workflow
from engine.scheduler import sync_schedule
from credentials.models import Credential
from .models import Workflow
from .serializers import (
    DefinitionSerializer, SelectionSerializer, VersionSerializer, WorkflowSerializer,
)


def owned(user):
    return Workflow.objects.filter(owner=user).select_related("active_version").annotate(
        latest_version=Max("versions__version_number")
    )


def workflow(request, pk, lock=False):
    # Lock just the parent row, without joining nullable version rows.
    rows = Workflow.objects.select_for_update() if lock else Workflow.objects.all()
    return get_object_or_404(rows, owner=request.user, pk=pk)


def selected_version(request, flow):
    selection = SelectionSerializer(data=request.data)
    selection.is_valid(raise_exception=True)
    return get_object_or_404(flow.versions, pk=selection.validated_data["version_id"])


def validation_result(errors):
    return Response({"valid": not errors, "errors": errors}, status=400 if errors else 200)


def append_version(flow, definition, owner):
    # Both callers hold the workflow lock until this transaction finishes.
    errors = validate_workflow(definition, owner)
    if errors:
        return validation_result(errors)
    summary = definition.get("change_summary", "")
    for node in definition["nodes"]:
        if node["type"] == "http" and "credential_id" in node["config"]:
            get_object_or_404(Credential.objects.select_for_update(), owner=owner,
                              pk=node["config"]["credential_id"])
    latest = flow.versions.first()
    number = latest.version_number + 1 if latest else 1
    version = flow.versions.create(
        version_number=number, created_by=owner,
        nodes=definition["nodes"], edges=definition["edges"],
        change_summary=summary.strip() or ("Initial workflow" if number == 1 else "Updated workflow"),
    )
    flow.save(update_fields=["updated_at"])
    return Response(DefinitionSerializer(version).data, status=201)


class Workflows(APIView):
    def get(self, request):
        return Response(WorkflowSerializer(owned(request.user), many=True).data)

    def post(self, request):
        if isinstance(request.data, dict) and ("nodes" in request.data or "edges" in request.data):
            return validation_result(["Create the workflow first, then save a version."])
        form = WorkflowSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        form.save(owner=request.user)
        return Response(form.data, status=201)


class WorkflowDetail(APIView):
    def get(self, request, pk):
        flow = get_object_or_404(owned(request.user), pk=pk)
        return Response(WorkflowSerializer(flow).data)

    @transaction.atomic
    def patch(self, request, pk):
        flow = workflow(request, pk, lock=True)
        if not isinstance(request.data, dict) or set(request.data) - {"name", "description"}:
            return Response({"detail": "Only name and description can be edited."}, status=400)
        form = WorkflowSerializer(flow, data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        form.save()
        return self.get(request, pk)

    @transaction.atomic
    def delete(self, request, pk):
        flow = workflow(request, pk, lock=True)
        if flow.is_active:
            return Response({"detail": "Deactivate the workflow before deleting it."}, status=409)
        if flow.runs.exists():
            return Response({"detail": "Workflows with execution history cannot be deleted."}, status=409)
        flow.delete()
        return Response(status=204)


class Versions(APIView):
    def get(self, request, pk):
        versions = workflow(request, pk).versions.defer("nodes", "edges")
        return Response(VersionSerializer(versions, many=True).data)

    @transaction.atomic
    def post(self, request, pk):
        return append_version(workflow(request, pk, lock=True), request.data, request.user)


class VersionDetail(APIView):
    def get(self, request, pk, version_id):
        version = get_object_or_404(workflow(request, pk).versions, pk=version_id)
        return Response(DefinitionSerializer(version).data)


class Validate(APIView):
    def post(self, request, pk):
        workflow(request, pk)
        return validation_result(validate_workflow(request.data, request.user))


class Activate(APIView):
    @transaction.atomic
    def post(self, request, pk):
        flow = workflow(request, pk, lock=True)
        version = selected_version(request, flow)
        errors = validate_workflow({"nodes": version.nodes, "edges": version.edges}, request.user)
        if errors:
            return validation_result(errors)
        flow.active_version = version
        flow.is_active = True
        flow.save(update_fields=["active_version", "is_active", "updated_at"])
        sync_schedule(flow)
        return Response(WorkflowSerializer(owned(request.user).get(pk=pk)).data)


class Deactivate(APIView):
    @transaction.atomic
    def post(self, request, pk):
        flow = workflow(request, pk, lock=True)
        flow.is_active = False
        flow.save(update_fields=["is_active", "updated_at"])
        sync_schedule(flow)
        return Response(WorkflowSerializer(owned(request.user).get(pk=pk)).data)


class Restore(APIView):
    @transaction.atomic
    def post(self, request, pk):
        flow = workflow(request, pk, lock=True)
        version = selected_version(request, flow)
        if not flow.versions.filter(version_number__gt=version.version_number).exists():
            return validation_result(["Choose an earlier version to restore."])
        return append_version(flow, {
            "nodes": version.nodes, "edges": version.edges,
            "change_summary": f"Restored from Version {version.version_number}",
        }, request.user)
