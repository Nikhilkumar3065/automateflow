from threading import Event, Thread

from django.conf import settings
from django.db import DatabaseError, connection, connections, transaction
from django.db.models import Q
from django.utils import timezone

from executions.models import WorkflowRun
from executions.services import RunError
from . import executor
from .retry import check_replay


def renew_lease(run, stop):
    """A blocked network read can outlast a socket timeout. Renew only while owned."""
    try:
        while not stop.wait(executor.LEASE.total_seconds() / 3):
            now = timezone.now()
            if now >= run.deadline_at:
                return
            updated = WorkflowRun.objects.filter(
                pk=run.pk, status="running", worker_id=run.worker_id, lease_expires_at__gt=now
            ).update(lease_expires_at=now + executor.LEASE)
            if not updated:
                return
    except DatabaseError:
        # No ownership extension on a failed write. Expired owners cannot commit.
        return
    finally:
        connections.close_all()


def process_claim(run):
    stop = Event()
    heartbeat = Thread(target=renew_lease, args=(run, stop), daemon=True)
    heartbeat.start()
    try:
        return executor.execute_run(run)
    finally:
        stop.set()
        heartbeat.join(timeout=1)


@transaction.atomic
def recover_one(pk):
    now = timezone.now()
    rows = WorkflowRun.objects.filter(pk=pk, status="running")
    if connection.features.has_select_for_update:
        rows = rows.select_for_update(skip_locked=connection.features.has_select_for_update_skip_locked)
    run = rows.first()
    if not run or run.lease_expires_at and run.lease_expires_at > now:
        return
    state = run.execution_state if isinstance(run.execution_state, dict) else {}
    count = state.get("recovery_count", 0)
    interrupted = list(run.step_runs.filter(status="running"))
    reason = "Worker lease expired." if run.lease_expires_at else "Worker lease missing."
    failure = ""
    try:
        if not run.lease_expires_at or not run.worker_id or not run.started_at:
            raise RunError("Missing worker ownership information. Automatic recovery stopped.")
        if type(count) is not int or count < 0 or count >= settings.MAX_STEP_ATTEMPTS:
            raise RunError("Worker recovery limit exhausted.")
        executor.check_deadline(run)
        nodes, state, _, active = executor.read_checkpoint(run, recovering=True)
        if active:
            check_replay(run, nodes[active.node_id], active)
            state["resume"] = [active.node_id, active.attempt]
    except RunError as exc:
        failure = str(exc)
    except (ValueError, KeyError, TypeError, IndexError):
        failure = "Invalid execution checkpoint. Automatic recovery stopped."

    for step in interrupted:
        executor.finish_step(step, now, "interrupted", {},
                             "Worker stopped before this attempt recorded a final result.")
    state.update(recovery_count=count + 1 if type(count) is int else 1,
                 last_recovered_at=now.isoformat(), last_recovery_reason=reason)
    if interrupted:
        state["interrupted_attempt"] = interrupted[0].attempt
    # The run row remains locked through the attempt and queue updates on PostgreSQL.
    run.execution_state = state
    run.status = "failed" if failure else "queued"
    run.failed_node = run.current_node if failure else ""
    run.error_message = failure
    run.current_node = ""
    run.finished_at = now if failure else None
    run.next_attempt_at = now
    run.worker_id = ""
    run.lease_expires_at = None
    run.save(update_fields=["execution_state", "status", "failed_node", "error_message", "current_node",
                            "finished_at", "next_attempt_at", "worker_id", "lease_expires_at", "updated_at"])
    return run.status


def recover_expired():
    rows = WorkflowRun.objects.filter(status="running").filter(
        Q(lease_expires_at__lte=timezone.now()) | Q(lease_expires_at__isnull=True)
    )
    keys = list(rows.order_by("lease_expires_at").values_list("pk", flat=True)[:25])
    for key in keys:
        recover_one(key)
