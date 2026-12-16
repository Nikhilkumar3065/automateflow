from django.contrib import admin
from .models import Credential


@admin.register(Credential)
class CredentialAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "owner",
        "credential_type",
        "created_at",
        "updated_at",
    )

    list_filter = ("credential_type",)

    search_fields = ("name", "owner__username")

    fields = (
        "name",
        "owner",
        "credential_type",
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