import hashlib
import json
import re
import uuid
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from workflows.models import Workflow
from .models import WebhookEvent
from .services import RunError, queue_run, validate_input


class EventConflict(RunError):
    pass


def accept_webhook(token, payload, header):
    validate_input(payload)
    anonymous = header is None and "event_id" not in payload
    key = header if header is not None else payload.get("event_id")
    limit = WebhookEvent._meta.get_field("event_key").max_length
    if not anonymous and (not isinstance(key, str) or len(key) > limit
                          or not re.fullmatch(r"[A-Za-z0-9._:-]+", key)):
        raise RunError("Invalid event identifier.")
    normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(normalized.encode()).hexdigest()

    with transaction.atomic():
        flow = Workflow.objects.select_for_update().get(webhook_token=token)
        if anonymous:
            # The workflow lock serializes the lookup and insert. Explicit keys cannot start with !.
            recent = flow.webhook_events.filter(
                event_key__startswith="!", payload_hash=digest,
                received_at__gt=timezone.now() - timedelta(seconds=60),
            ).select_related("run").first()
            if recent:
                return recent.run, True
            key = "!" + str(uuid.uuid4())
        events = WebhookEvent.objects.filter(workflow=flow, event_key=key).select_related("run")
        event = events.first()
        if not event:
            if not flow.is_active:
                raise Workflow.DoesNotExist
            try:
                # Roll back the run as well if another insert wins the unique key.
                with transaction.atomic():
                    run = queue_run(flow, "webhook", payload)
                    WebhookEvent.objects.create(workflow=flow, event_key=key, payload_hash=digest, run=run)
                return run, False
            except IntegrityError:
                event = events.first()
                if not event:
                    raise
        if event.payload_hash != digest:
            raise EventConflict("This event identifier has already been used with different input.")
        return event.run, True
