from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from executions.models import Schedule, WorkflowRun
from executions.services import RunError, queue_run, trigger_config
from workflows.models import Workflow


def sync_schedule(flow):
    # Activation already holds the workflow lock.
    config = trigger_config(flow.active_version) if flow.is_active else {}
    if config.get("trigger_type") != "schedule":
        Schedule.objects.filter(workflow=flow).update(is_enabled=False, updated_at=timezone.now())
        return
    interval = config["interval_seconds"]
    Schedule.objects.update_or_create(workflow=flow, defaults={
        "is_enabled": True, "interval_seconds": interval,
        "next_run_at": timezone.now() + timedelta(seconds=interval),
    })


@transaction.atomic
def accept_due(workflow_id, now):
    # Always lock workflow before schedule, just like activation and deactivation.
    flow = Workflow.objects.select_for_update().filter(pk=workflow_id, is_active=True).first()
    if not flow:
        return
    schedule = Schedule.objects.select_for_update().filter(
        workflow=flow, is_enabled=True, next_run_at__lte=now
    ).first()
    if not schedule:
        return
    due = schedule.next_run_at
    if not WorkflowRun.objects.filter(workflow=flow, trigger_type="schedule", scheduled_for=due).exists():
        queue_run(flow, "schedule", {
            "scheduled_for": due.isoformat(), "trigger_type": "schedule",
        }, scheduled_for=due)
    # Keep the original cadence and skip all other missed ticks.
    interval = timedelta(seconds=schedule.interval_seconds)
    schedule.last_run_at = due
    schedule.next_run_at = due + ((now - due) // interval + 1) * interval
    schedule.save(update_fields=["last_run_at", "next_run_at", "updated_at"])


def queue_due_schedules(now=None):
    now = now or timezone.now()
    due = Schedule.objects.filter(is_enabled=True, workflow__is_active=True, next_run_at__lte=now)
    for key in list(due.order_by("next_run_at").values_list("workflow_id", flat=True)):
        try:
            accept_due(key, now)
        except RunError:
            # An invalid definition must not block the rest of the queue.
            continue
