"""Leaderboard and head-to-head aggregation over rated responses."""
from __future__ import annotations

from collections import defaultdict

from django.conf import settings

from ..models import HumanRating, ModelResponse

DIMENSIONS = settings.RATING_DIMENSIONS


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def _filtered_ratings(category: str | None, difficulty: str | None):
    """All ratings whose parent task matches the optional filters."""
    qs = HumanRating.objects.select_related("response", "response__task")
    if category:
        qs = qs.filter(response__task__category=category)
    if difficulty:
        qs = qs.filter(response__task__difficulty=difficulty)
    return qs


def leaderboard(category: str | None = None, difficulty: str | None = None) -> list[dict]:
    """Average scores per model across the (optionally filtered) rated set."""
    dim_scores: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    overall_scores: dict[str, list[float]] = defaultdict(list)
    latencies: dict[str, list[int]] = defaultdict(list)
    response_ids: dict[str, set[int]] = defaultdict(set)
    rating_counts: dict[str, int] = defaultdict(int)

    for rating in _filtered_ratings(category, difficulty):
        model = rating.response.model_name
        rating_counts[model] += 1
        response_ids[model].add(rating.response_id)
        latencies[model].append(rating.response.latency_ms)
        for dim in DIMENSIONS:
            score = rating.scores.get(dim)
            if isinstance(score, (int, float)):
                dim_scores[model][dim].append(score)
        if rating.overall:
            overall_scores[model].append(rating.overall)

    rows = []
    for model in sorted(rating_counts):
        per_dim = {dim: _mean(dim_scores[model][dim]) for dim in DIMENSIONS}
        rows.append(
            {
                "model_name": model,
                "overall": _mean(overall_scores[model]),
                "dimensions": per_dim,
                "num_ratings": rating_counts[model],
                "num_responses_rated": len(response_ids[model]),
                "avg_latency_ms": round(sum(latencies[model]) / len(latencies[model]))
                if latencies[model]
                else None,
            }
        )
    rows.sort(key=lambda r: (r["overall"] is not None, r["overall"] or 0), reverse=True)
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank
    return rows


def _model_task_scores(category: str | None, difficulty: str | None):
    """(model, task_id) -> mean overall score across that response's ratings."""
    bucket: dict[tuple[str, int], list[float]] = defaultdict(list)
    for rating in _filtered_ratings(category, difficulty):
        if rating.overall:
            key = (rating.response.model_name, rating.response.task_id)
            bucket[key].append(rating.overall)
    return {key: sum(v) / len(v) for key, v in bucket.items()}


def head_to_head(
    model_a: str,
    model_b: str,
    category: str | None = None,
    difficulty: str | None = None,
    margin: float = 0.0,
) -> dict:
    """Compare two models task-by-task over their rated responses.

    A task counts only when *both* models were rated on it. ``margin`` lets a
    score gap smaller than the threshold count as a tie.
    """
    scores = _model_task_scores(category, difficulty)
    tasks_a = {task_id: s for (m, task_id), s in scores.items() if m == model_a}
    tasks_b = {task_id: s for (m, task_id), s in scores.items() if m == model_b}
    shared = sorted(set(tasks_a) & set(tasks_b))

    wins_a = wins_b = ties = 0
    per_task = []
    for task_id in shared:
        sa, sb = tasks_a[task_id], tasks_b[task_id]
        diff = sa - sb
        if abs(diff) <= margin:
            outcome, ties = "tie", ties + 1
        elif diff > 0:
            outcome, wins_a = model_a, wins_a + 1
        else:
            outcome, wins_b = model_b, wins_b + 1
        per_task.append(
            {
                "task_id": task_id,
                "score_a": round(sa, 3),
                "score_b": round(sb, 3),
                "winner": outcome,
            }
        )

    total = len(shared)
    return {
        "model_a": model_a,
        "model_b": model_b,
        "compared_tasks": total,
        "wins_a": wins_a,
        "wins_b": wins_b,
        "ties": ties,
        "win_rate_a": round(wins_a / total * 100, 1) if total else None,
        "win_rate_b": round(wins_b / total * 100, 1) if total else None,
        "per_task": per_task,
    }


def response_summary(response: ModelResponse) -> dict:
    """Per-response averages used in the side-by-side comparison view."""
    ratings = list(response.ratings.all())
    per_dim = {}
    for dim in DIMENSIONS:
        vals = [r.scores.get(dim) for r in ratings]
        vals = [v for v in vals if isinstance(v, (int, float))]
        per_dim[dim] = _mean(vals)
    overall = _mean([r.overall for r in ratings if r.overall])
    return {"dimensions": per_dim, "overall": overall, "num_ratings": len(ratings)}
