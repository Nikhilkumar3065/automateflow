import uuid

from django.db import models
from django.utils import timezone


class WorkflowRun(models.Model):

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        RETRYING = "retrying", "Retrying"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    class TriggerType(models.TextChoices):
        MANUAL = "manual", "Manual"
        WEBHOOK = "webhook", "Webhook"
        SCHEDULE = "schedule", "Schedule"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    workflow = models.ForeignKey(
        "workflows.Workflow",
        on_delete=models.CASCADE,
        related_name="runs",
    )

    version = models.ForeignKey(
        "workflows.WorkflowVersion",
        on_delete=models.RESTRICT,
        related_name="runs",
    )

    trigger_type = models.CharField(
        max_length=20,
        choices=TriggerType.choices,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
        db_index=True,
    )

    input_data = models.JSONField(default=dict)
    output_data = models.JSONField(default=dict)

    execution_state = models.JSONField(default=dict)

    current_node = models.CharField(
        max_length=100,
        blank=True,
    )

    failed_node = models.CharField(
        max_length=100,
        blank=True,
    )

    error_message = models.TextField(blank=True)

    retry_count = models.PositiveIntegerField(default=0)
    executed_steps = models.PositiveIntegerField(default=0)

    ai_calls = models.PositiveIntegerField(default=0)

    input_tokens = models.PositiveBigIntegerField(default=0)
    output_tokens = models.PositiveBigIntegerField(default=0)

    estimated_cost = models.DecimalField(
        max_digits=12,
        decimal_places=8,
        default=0,
    )

    worker_id = models.CharField(
        max_length=100,
        blank=True,
    )

    lease_expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    next_attempt_at = models.DateTimeField(
        default=timezone.now,
    )

    scheduled_for = models.DateTimeField(
        null=True,
        blank=True,
    )

    deadline_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    started_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    finished_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["status", "next_attempt_at"]
            ),
            models.Index(
                fields=["status", "lease_expires_at"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["workflow", "scheduled_for"],
                condition=models.Q(
                    trigger_type="schedule",
                    scheduled_for__isnull=False,
                ),
                name="unique_scheduled_workflow_run",
            ),
        ]

    def __str__(self):
        return f"{self.workflow.name} - {self.status}"


class StepRun(models.Model):

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        INTERRUPTED = "interrupted", "Interrupted"
        SKIPPED = "skipped", "Skipped"

    run = models.ForeignKey(
        WorkflowRun,
        on_delete=models.CASCADE,
        related_name="step_runs",
    )

    node_id = models.CharField(max_length=100)
    node_name = models.CharField(max_length=200)
    node_type = models.CharField(max_length=50)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RUNNING,
    )

    attempt = models.PositiveIntegerField(default=1)

    input_data = models.JSONField(default=dict)
    output_data = models.JSONField(default=dict)

    error_message = models.TextField(blank=True)

    duration_ms = models.PositiveBigIntegerField(default=0)

    started_at = models.DateTimeField(
        default=timezone.now,
    )

    finished_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["started_at", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["run", "node_id", "attempt"],
                name="unique_step_run_attempt",
            ),
            models.CheckConstraint(
                condition=models.Q(attempt__gte=1),
                name="step_run_attempt_positive",
            ),
        ]

    def __str__(self):
        return (
            f"{self.node_name} - "
            f"Attempt {self.attempt} - {self.status}"
        )


class WebhookEvent(models.Model):

    workflow = models.ForeignKey(
        "workflows.Workflow",
        on_delete=models.CASCADE,
        related_name="webhook_events",
    )

    event_key = models.CharField(max_length=128)

    payload_hash = models.CharField(max_length=64)

    run = models.OneToOneField(
        WorkflowRun,
        on_delete=models.CASCADE,
        related_name="webhook_event",
    )

    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["workflow", "event_key"],
                name="unique_workflow_webhook_event",
            ),
        ]

    def __str__(self):
        return f"{self.workflow_id} - {self.event_key}"


class Schedule(models.Model):

    workflow = models.OneToOneField(
        "workflows.Workflow",
        on_delete=models.CASCADE,
        related_name="schedule",
    )

    interval_seconds = models.PositiveIntegerField(
        default=60,
    )

    is_enabled = models.BooleanField(default=False)

    next_run_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )

    last_run_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(interval_seconds__gte=1),
                name="schedule_interval_positive",
            ),
        ]

    def __str__(self):
        return f"Schedule - {self.workflow.name}"


class StoredRecord(models.Model):

    workflow = models.ForeignKey(
        "workflows.Workflow",
        on_delete=models.CASCADE,
        related_name="records",
    )

    run = models.ForeignKey(
        WorkflowRun,
        on_delete=models.CASCADE,
        related_name="records",
    )

    node_id = models.CharField(max_length=100)

    collection = models.CharField(
        max_length=100,
        default="default",
    )

    data = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["run", "node_id"],
                name="unique_record_per_run_node",
            ),
        ]

    def __str__(self):
        return f"{self.collection} - {self.id}"

class AITestBudget(models.Model):
    """Shared conservative reservations for the last minute of step previews."""
    owner = models.OneToOneField("auth.User", on_delete=models.CASCADE, primary_key=True)
    reservations = models.JSONField(default=list)
