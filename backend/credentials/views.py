from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from workflows.models import WorkflowVersion
from .models import Credential


FIELDS = ("id", "name", "credential_type", "created_at", "updated_at")
SECRET_FIELDS = {"api_key": {"api_key"}, "bearer_token": {"token"}, "basic_auth": {"username", "password"}}


def metadata(item):
    return {field: getattr(item, field) for field in FIELDS}


def save_item(item, data, create=False):
    if not isinstance(data, dict) or set(data) - {"name", "credential_type", "secret"}:
        return Response({"detail": "Invalid credential request."}, status=400)
    name = data.get("name", item.name)
    kind = data.get("credential_type", item.credential_type)
    if not isinstance(name, str) or not name.strip() or len(name) > 150 or "\x00" in name:
        return Response({"detail": "Enter a name up to 150 characters."}, status=400)
    if not isinstance(kind, str) or kind not in SECRET_FIELDS or not create and kind != item.credential_type:
        return Response({"detail": "Unsupported credential type or type change."}, status=400)
    item.name = name.strip()
    item.credential_type = kind
    if create or "secret" in data:
        secret = data.get("secret")
        if not isinstance(secret, dict) or set(secret) != SECRET_FIELDS[kind] or not all(
            isinstance(value, str) and value.strip() and len(value) <= 4096
            and value.isprintable() and value.isascii() for value in secret.values()
        ) or ":" in secret.get("username", ""):
            return Response({"detail": "Provide valid nonempty credential fields."}, status=400)
        try:
            item.set_secret(secret)
        except ValueError:
            return Response({"detail": "Credential encryption unavailable."}, status=503)
    item.save()
    return Response(metadata(item), status=201 if create else 200)


class Credentials(APIView):
    def get(self, request):
        return Response(list(Credential.objects.filter(owner=request.user).values(*FIELDS)))

    def post(self, request):
        return save_item(Credential(owner=request.user), request.data, create=True)


class Detail(APIView):
    def get(self, request, pk):
        return Response(metadata(get_object_or_404(Credential, pk=pk, owner=request.user)))

    @transaction.atomic
    def patch(self, request, pk):
        item = get_object_or_404(Credential.objects.select_for_update(), pk=pk, owner=request.user)
        return save_item(item, request.data)

    @transaction.atomic
    def delete(self, request, pk):
        item = get_object_or_404(Credential.objects.select_for_update(), pk=pk, owner=request.user)
        versions = WorkflowVersion.objects.filter(workflow__owner=request.user).values_list("nodes", flat=True)
        for nodes in versions.iterator():
            if any(n.get("config", {}).get("credential_id") == pk for n in nodes):
                return Response({"detail": "A saved workflow version uses this credential."}, status=409)
        item.delete()
        return Response(status=204)
