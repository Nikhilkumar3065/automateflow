from rest_framework import serializers

from .models import Workflow, WorkflowVersion


class WorkflowSerializer(serializers.ModelSerializer):
    latest_version = serializers.IntegerField(read_only=True, allow_null=True)
    active_version = serializers.IntegerField(
        source="active_version.version_number", read_only=True, allow_null=True
    )
    description = serializers.CharField(required=False, allow_blank=True, max_length=4000)

    class Meta:
        model = Workflow
        fields = ("id", "name", "description", "is_active", "latest_version",
                  "active_version", "created_at", "updated_at")
        read_only_fields = ("is_active", "created_at", "updated_at")


class VersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowVersion
        fields = ("id", "version_number", "change_summary", "created_by", "created_at")


class DefinitionSerializer(VersionSerializer):
    class Meta(VersionSerializer.Meta):
        fields = VersionSerializer.Meta.fields + ("nodes", "edges")


class SelectionSerializer(serializers.Serializer):
    version_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
