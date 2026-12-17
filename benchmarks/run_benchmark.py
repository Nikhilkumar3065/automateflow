"""Run once per approved evaluation. Never load the application database."""
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "backend"))


def setup():
    os.environ.update(DB_ENGINE="sqlite", DJANGO_SETTINGS_MODULE="automateflow.settings")
    import django
    from django.conf import settings
    settings.DATABASES["default"]["NAME"] = ":memory:"
    django.setup()
    from django.core.management import call_command
    from django.contrib.auth import get_user_model
    call_command("migrate", verbosity=0)
    return get_user_model().objects.create_user(username="evaluation")


def activate(user, graph):
    from workflows.models import Workflow
    from copilot.views import validate
    validate(graph, user)
    flow = Workflow.objects.create(owner=user, name=graph.get("name", "Example"))
    flow.active_version = flow.versions.create(version_number=1, created_by=user,
                                               nodes=graph["nodes"], edges=graph["edges"])
    flow.is_active = True
    flow.save()
    return flow


def evaluate(row, user, answer):
    from django.db import transaction
    from django.utils import timezone
    from engine.executor import claim_run
    from engine.recovery import process_claim
    from executions.services import trigger_config, queue_run
    graph = answer["definition"]
    from copilot.views import validate
    validate(graph, user)
    row.update(answer, valid=True)
    expected = row["expected"]
    types = [n["type"] for n in graph["nodes"]]
    if set(types) - {"trigger", "storage", "transform", "condition"}:
        row["reason"] = "Unrequested external or AI action blocked."
        return
    if not isinstance(expected, dict):
        row["clarification"] = bool(answer["missing"])
        row["reason"] = ("Asked for clarification without external actions." if row["clarification"]
                         else "Missing clarification for an underspecified task.")
        # Exercise local drafts separately. They still receive no execution credit.
        if len(types) > 1 and "attempts" in row:
            flow = activate(user, graph)
            config = trigger_config(flow.active_version)
            kind = config["trigger_type"]
            if kind != "webhook":
                with transaction.atomic():
                    if kind == "manual":
                        run = queue_run(flow, kind)
                    else:
                        now = timezone.now()
                        run = queue_run(flow, kind, {"scheduled_for": now.isoformat(),
                                                    "trigger_type": kind}, scheduled_for=now)
                process_claim(claim_run("benchmark"))
                run.refresh_from_db()
                row["execution"].append(dict(status=run.status, error=run.error_message,
                                             records=list(run.records.values("collection", "data")),
                                             outputs=run.execution_state["outputs"]))
        return
    if len(types) == 1:
        row["reason"] = "Clarification or incomplete draft." if answer["missing"] else "No testable task."
        return
    flow = activate(user, graph)
    config = trigger_config(flow.active_version)
    kind = config["trigger_type"]
    matches = kind == expected["trigger"] and config.get("interval_seconds") == expected.get("interval")
    if len({c["collection"] for c in expected["cases"]}) > 1:
        matches &= "condition" in types
    for case in expected["cases"]:
        with transaction.atomic():
            run = queue_run(flow, kind, case["input"], timezone.now() if kind == "schedule" else None)
        claimed = claim_run("benchmark")
        if not claimed or claimed.pk != run.pk:
            raise RuntimeError("Unexpected queue state.")
        process_claim(claimed)
        run.refresh_from_db()
        records = list(run.records.values("collection", "data"))
        outputs = run.execution_state["outputs"]
        row["execution"].append(dict(status=run.status, error=run.error_message,
                                     records=records, outputs=outputs))
        if run.status != "success":
            row["reason"] = run.error_message or run.status
            return
        if expected.get("transform"):
            matches &= any(n["type"] == "transform" and outputs.get(n["id"]) == case["output"]
                           for n in graph["nodes"])
        if case["collection"]:
            matches &= records == [dict(collection=case["collection"], data=case["output"])]
        else:
            matches &= not records and run.output_data == case["output"]
    row.update(runnable=True, correct=matches,
               reason=None if matches else "Trigger, mapping or output mismatch.")


def replay(filename="results.json"):
    """Score saved graphs again offline, including drafts with follow-up questions."""
    user = setup()
    target = HERE / filename
    rows = json.loads(target.read_text())
    for row in rows:
        if row["definition"]:
            recorded = row["runnable"], row["correct"], row["execution"]
            row.update(execution=[], runnable=False, correct=False)
            evaluate(row, user, {"definition": row["definition"], "missing": row["missing"]})
            print(row["prompt"], row["runnable"], row["correct"])
            # A resumed session starts with a fresh SQLite sequence. Compare the
            # saved data and collection, ignoring only generated storage IDs.
            for node in row["definition"]["nodes"]:
                if node["type"] == "storage":
                    for case in recorded[2] + row["execution"]:
                        output = case["outputs"].get(node["id"])
                        if output and output.get("saved") and type(output.get("record_id")) is int:
                            del output["record_id"]
            if recorded != (row["runnable"], row["correct"], row["execution"]):
                raise SystemExit("Offline replay differs from saved results.")


def main():
    prompts = json.loads((HERE / "prompts.json").read_text())
    if len(prompts) != 15:
        raise SystemExit("Expected exactly 15 prompts.")
    user = setup()
    from django.conf import settings
    from copilot.views import Copilot
    from executions.services import RunError
    # This process has one owner, no web server and only an in-memory ledger.
    settings.MAX_AI_CALLS = 30
    baseline = json.loads((HERE / "results.json").read_text())
    if len(baseline) != 15 or any(r[k] != v for p, r in zip(prompts, baseline) for k, v in p.items()):
        raise SystemExit("Baseline prompts or cases changed.")
    # Historical reservations include the five live example calls.
    prior = sum(Decimal(r["estimated_usd"]) for r in baseline) + Decimal("0.000376")
    remaining = min(Decimal(str(settings.MAX_AI_COST)), Decimal("0.10")) - prior
    if remaining <= 0:
        raise SystemExit("No remaining evaluation allowance.")
    settings.MAX_AI_COST = float(remaining)
    rows = [dict(p, model=settings.GEMINI_MODEL, usage=[], correction=False,
                 definition=None, valid=None, execution=[], runnable=False, correct=False,
                 reason="Pending") for p in prompts]
    target = HERE / "results_final.json"
    if target.exists():
        raise SystemExit("Existing evaluation preserved. Use --replay. A new paid run needs approval.")
    with target.open("x") as out:
        json.dump(rows, out)
    stop = None
    for i, row in enumerate(rows, 1):
        row.update(attempts=[], schema_valid=None, assumptions=[], warnings=[], missing=[])
        if stop:
            row["reason"] = "Not attempted after " + stop
        else:
            try:
                answer = Copilot(action="generate").respond(
                    user, {"prompt": row["prompt"]}, row["usage"], trace=row["attempts"])
                row["schema_valid"] = True
                evaluate(row, user, answer)
            except RunError as exc:
                row["reason"] = stop = str(exc)
            except ValueError as exc:
                row["schema_valid"] = any("answer" in a and a["attempt"] == len(row["usage"])
                                          for a in row["attempts"])
                row.update(valid=False, reason=str(exc)[:500])
            except Exception as exc:
                row["reason"] = stop = type(exc).__name__
        row["correction"] = len(row["usage"]) > 1
        amounts = (Decimal(u["estimated_cost"]) for u in row["usage"])
        row["estimated_usd"] = str(sum(amounts, Decimal(0)))
        pending = target.with_suffix(".tmp")
        pending.write_text(json.dumps(rows, indent=2) + "\n")
        pending.replace(target)
        print(i, row["runnable"], row["correct"], row["reason"], flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--replay"]:
        replay()
    elif sys.argv[1:] == ["--replay-final"]:
        replay("results_final.json")
    elif sys.argv[1:] == ["--live"]:
        main()
    else:
        sys.exit("Choose --replay for offline scoring or --live for a new authorized evaluation.")
