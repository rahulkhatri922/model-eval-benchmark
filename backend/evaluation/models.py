"""Domain models for the evaluation benchmark.

Three tables mirror the annotation pipeline:

    EvalTask ──< ModelResponse ──< HumanRating

A task is dispatched to every configured model (one ModelResponse each), and
each response can be scored by one or more human reviewers (a HumanRating each).
"""
from django.conf import settings
from django.db import models


class Category(models.TextChoices):
    CODING = "coding", "Coding"
    WRITING = "writing", "Writing"
    REASONING = "reasoning", "Reasoning"
    FACTUAL = "factual", "Factual"


class Difficulty(models.TextChoices):
    EASY = "easy", "Easy"
    MEDIUM = "medium", "Medium"
    HARD = "hard", "Hard"


class EvalTask(models.Model):
    """A single standardized evaluation prompt."""

    prompt_text = models.TextField()
    category = models.CharField(max_length=16, choices=Category.choices)
    difficulty = models.CharField(max_length=16, choices=Difficulty.choices)
    expected_output = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"[{self.category}/{self.difficulty}] {self.prompt_text[:60]}"


class ModelResponse(models.Model):
    """One model's answer to a task, with timing/usage metadata."""

    task = models.ForeignKey(EvalTask, related_name="responses", on_delete=models.CASCADE)
    model_name = models.CharField(max_length=64)
    response_text = models.TextField(blank=True, default="")
    latency_ms = models.PositiveIntegerField(default=0)
    token_count = models.PositiveIntegerField(default=0)
    is_error = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["model_name", "id"]
        # A task is answered once per model per run; re-running replaces responses.
        constraints = [
            models.UniqueConstraint(
                fields=["task", "model_name"], name="unique_response_per_model_task"
            )
        ]

    def __str__(self) -> str:
        return f"{self.model_name} → task {self.task_id}"


class HumanRating(models.Model):
    """A reviewer's multi-dimension score for a single response."""

    response = models.ForeignKey(
        ModelResponse, related_name="ratings", on_delete=models.CASCADE
    )
    rated_by = models.CharField(max_length=80, default="reviewer")
    scores = models.JSONField(default=dict)  # {accuracy, coherence, completeness, helpfulness} each 1-5
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        # One rating per reviewer per response (submitting again updates it).
        constraints = [
            models.UniqueConstraint(
                fields=["response", "rated_by"], name="unique_rating_per_reviewer"
            )
        ]

    def __str__(self) -> str:
        return f"{self.rated_by} rated response {self.response_id}"

    @property
    def overall(self) -> float:
        """Mean of the four dimension scores (0 when unscored)."""
        vals = [self.scores.get(dim) for dim in settings.RATING_DIMENSIONS]
        vals = [v for v in vals if isinstance(v, (int, float))]
        return round(sum(vals) / len(vals), 3) if vals else 0.0
