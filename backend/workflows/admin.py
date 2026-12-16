from django.contrib import admin
from .models import Workflow, WorkflowVersion


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "owner",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = ("is_active", "created_at")

    search_fields = ("name", "owner__username")

    fields = (
        "name",
        "description",
        "owner",
        "is_active",
        "active_version",
        "created_at",
        "updated_at",
    )

    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WorkflowVersion)
class WorkflowVersionAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "workflow",
        "version_number",
        "created_by",
        "created_at",
    )

    search_fields = ("workflow__name",)

    fields = (
        "workflow",
        "version_number",
        "change_summary",
        "created_by",
        "created_at",
    )

    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False