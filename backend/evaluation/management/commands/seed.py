"""Seed evaluation tasks from the /eval_tasks JSON fixtures.

    python manage.py seed                # load tasks (idempotent)
    python manage.py seed --run          # also dispatch every task to all models
    python manage.py seed --demo-ratings # also add sample ratings from 2 reviewers
    python manage.py seed --fresh        # wipe tasks first, then load

The fixtures live outside the backend (../../eval_tasks) so they are shared,
language-agnostic data rather than Python code.
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from evaluation.models import EvalTask, HumanRating
from evaluation.services import dispatch

# backend/evaluation/management/commands/seed.py -> repo root -> eval_tasks
EVAL_TASKS_DIR = Path(
    settings.BASE_DIR.parent / "eval_tasks"
)

# Two synthetic reviewers with slightly different tendencies, used only for
# --demo-ratings so the leaderboard and inter-rater stats have data offline.
_REVIEWERS = {
    "alice": {"gpt-4": 5, "gpt-3.5": 3, "claude": 4},
    "bob": {"gpt-4": 4, "gpt-3.5": 3, "claude": 5},
}


class Command(BaseCommand):
    help = "Seed evaluation tasks (and optionally responses + demo ratings)."

    def add_arguments(self, parser):
        parser.add_argument("--fresh", action="store_true", help="Delete existing tasks first.")
        parser.add_argument("--run", action="store_true", help="Dispatch each task to all models.")
        parser.add_argument(
            "--demo-ratings",
            action="store_true",
            help="Add sample ratings from two reviewers (implies --run).",
        )

    def handle(self, *args, **options):
        if options["fresh"]:
            deleted, _ = EvalTask.objects.all().delete()
            self.stdout.write(f"Deleted existing tasks ({deleted} rows).")

        tasks = self._load_tasks()
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(tasks)} tasks."))

        run = options["run"] or options["demo_ratings"]
        if run:
            for task in tasks:
                dispatch.run_task(task)
            self.stdout.write(self.style.SUCCESS(f"Ran {len(tasks)} tasks against all models."))

        if options["demo_ratings"]:
            self._add_demo_ratings()
            self.stdout.write(self.style.SUCCESS("Added demo ratings from alice and bob."))

    def _load_tasks(self) -> list[EvalTask]:
        created = []
        for path in sorted(EVAL_TASKS_DIR.glob("*.json")):
            for item in json.loads(path.read_text()):
                task, _ = EvalTask.objects.get_or_create(
                    prompt_text=item["prompt_text"],
                    defaults={
                        "category": item["category"],
                        "difficulty": item["difficulty"],
                        "expected_output": item.get("expected_output", ""),
                    },
                )
                created.append(task)
        return created

    def _add_demo_ratings(self):
        from evaluation.models import ModelResponse

        for response in ModelResponse.objects.select_related("task"):
            # Harder tasks pull scores down a touch; add small per-reviewer noise.
            penalty = {"easy": 0, "medium": 0, "hard": 1}[response.task.difficulty]
            for reviewer, base in _REVIEWERS.items():
                center = max(1, base.get(response.model_name, 3) - penalty)
                scores = {
                    "accuracy": _clamp(center),
                    "coherence": _clamp(center + 1),
                    "completeness": _clamp(center - 1),
                    "helpfulness": _clamp(center),
                }
                HumanRating.objects.update_or_create(
                    response=response,
                    rated_by=reviewer,
                    defaults={"scores": scores, "notes": ""},
                )


def _clamp(value: int) -> int:
    return max(1, min(5, value))
