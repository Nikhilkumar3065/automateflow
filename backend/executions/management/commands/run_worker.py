import os
import time
import uuid

from django.core.management.base import BaseCommand
from django.db import DatabaseError, close_old_connections, connections

from engine.executor import claim_run
from engine.recovery import process_claim, recover_expired
from engine.scheduler import queue_due_schedules


class Command(BaseCommand):
    help = "Queue due schedules and process workflow runs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process at most one run and exit.")

    def handle(self, *args, **options):
        self.stdout.write("AutomateFlow worker started.")
        waiting = False
        try:
            while True:
                try:
                    close_old_connections()
                    recover_expired()
                    queue_due_schedules()
                    run = claim_run(f"{os.getpid()}-{uuid.uuid4()}")
                    if run:
                        waiting = False
                        self.stdout.write(f"Claimed run: {run.pk}")
                        result = process_claim(run)
                        self.stdout.write(f"Run result: {result or 'ownership changed'}")
                    elif not waiting:
                        self.stdout.write("Waiting for queued workflows...")
                        waiting = True
                except DatabaseError:
                    connections.close_all()
                    self.stderr.write("Database unavailable. Check the connection.")
                    run = None
                if options["once"]:
                    break
                if not run:
                    time.sleep(2)
        except KeyboardInterrupt:
            self.stdout.write("Worker stopped.")
        finally:
            connections.close_all()
