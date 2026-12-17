import uuid

from django.conf import settings
from django.db import models


class CopilotCall(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    model = models.CharField(max_length=100)
    input_tokens = models.PositiveBigIntegerField(null=True)
    output_tokens = models.PositiveBigIntegerField(null=True)
    thought_tokens = models.PositiveBigIntegerField(null=True)
    estimated_cost = models.DecimalField(max_digits=14, decimal_places=6)


class FixProposal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey("executions.WorkflowRun", on_delete=models.CASCADE)
    base = models.ForeignKey("workflows.WorkflowVersion", on_delete=models.CASCADE)
    original = models.CharField(max_length=204)
    replacement = models.CharField(max_length=204)
    status = models.CharField(max_length=10, default="pending")
