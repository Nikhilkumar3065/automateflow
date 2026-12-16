from django.contrib import admin

from .models import (
    WorkflowRun,
    StepRun,
    WebhookEvent,
    Schedule,
    StoredRecord,
)


class ReadOnlyAdmin(admin.ModelAdmin):

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WorkflowRun)
class WorkflowRunAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "workflow",
        "trigger_type",
        "status",
        "retry_count",
        "created_at",
    )

    list_filter = ("status", "trigger_type")

    search_fields = ("workflow__name",)

    fields = (
        "id",
        "workflow",
        "version",
        "trigger_type",
        "status",
        "retry_count",
        "executed_steps",
        "ai_calls",
        "input_tokens",
        "output_tokens",
        "estimated_cost",
        "created_at",
        "started_at",
        "finished_at",
    )

    readonly_fields = fields


@admin.register(StepRun)
class StepRunAdmin(ReadOnlyAdmin):

    list_display = (
        "run",
        "node_name",
        "node_type",
        "status",
        "attempt",
        "duration_ms",
    )

    list_filter = ("status", "node_type")

    fields = (
        "run",
        "node_id",
        "node_type",
        "status",
        "attempt",
        "duration_ms",
        "started_at",
        "finished_at",
    )

    readonly_fields = fields


@admin.register(WebhookEvent)
class WebhookEventAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "workflow",
        "run",
        "received_at",
    )

    fields = list_display
    readonly_fields = fields


@admin.register(Schedule)
class ScheduleAdmin(ReadOnlyAdmin):

    list_display = (
        "workflow",
        "interval_seconds",
        "is_enabled",
        "next_run_at",
        "last_run_at",
    )

    list_filter = ("is_enabled",)

    fields = list_display
    readonly_fields = fields


@admin.register(StoredRecord)
class StoredRecordAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "workflow",
        "run",
        "collection",
        "created_at",
    )

    search_fields = ("collection", "workflow__name")

    fields = list_display
    readonly_fields = fields