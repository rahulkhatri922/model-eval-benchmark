"""Inter-rater reliability: Cohen's kappa + simple percent agreement.

Kappa is computed pairwise between reviewers, per rated dimension, over the set
of responses both reviewers scored, then averaged (weighted by overlap size).
No SciPy dependency — the calculation is small and self-contained.
"""
from __future__ import annotations

from collections import defaultdict

from django.conf import settings

from ..models import HumanRating


def cohens_kappa(labels_a: list, labels_b: list) -> float | None:
    """Cohen's kappa for two aligned lists of categorical labels."""
    n = len(labels_a)
    if n == 0 or n != len(labels_b):
        return None

    categories = set(labels_a) | set(labels_b)
    observed = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n

    count_a = {c: labels_a.count(c) / n for c in categories}
    count_b = {c: labels_b.count(c) / n for c in categories}
    expected = sum(count_a[c] * count_b[c] for c in categories)

    if expected == 1.0:  # both raters used a single identical category
        return 1.0
    return round((observed - expected) / (1 - expected), 3)


def _ratings_by_dimension() -> dict[str, dict[str, dict[int, int]]]:
    """dimension -> rater -> {response_id: score} for every numeric score."""
    table: dict[str, dict[str, dict[int, int]]] = {
        dim: defaultdict(dict) for dim in settings.RATING_DIMENSIONS
    }
    for rating in HumanRating.objects.all().only("response_id", "rated_by", "scores"):
        for dim in settings.RATING_DIMENSIONS:
            score = rating.scores.get(dim)
            if isinstance(score, (int, float)):
                table[dim][rating.rated_by][rating.response_id] = int(round(score))
    return table


def inter_rater_agreement() -> dict:
    """Aggregate agreement across all reviewer pairs and dimensions."""
    table = _ratings_by_dimension()
    raters = sorted({r for dim in table.values() for r in dim})

    per_dimension = {}
    pair_count_total = 0
    kappa_weighted_sum = 0.0
    agree_weighted_sum = 0.0
    overlap_total = 0

    for dim, by_rater in table.items():
        dim_pairs = []
        dim_overlap = 0
        dim_kappa_sum = 0.0
        dim_agree_sum = 0.0
        for i in range(len(raters)):
            for j in range(i + 1, len(raters)):
                a, b = raters[i], raters[j]
                shared = sorted(set(by_rater.get(a, {})) & set(by_rater.get(b, {})))
                if not shared:
                    continue
                la = [by_rater[a][rid] for rid in shared]
                lb = [by_rater[b][rid] for rid in shared]
                kappa = cohens_kappa(la, lb)
                exact = sum(1 for x, y in zip(la, lb) if x == y) / len(shared)
                dim_pairs.append(
                    {
                        "rater_a": a,
                        "rater_b": b,
                        "n": len(shared),
                        "kappa": kappa,
                        "percent_agreement": round(exact * 100, 1),
                    }
                )
                dim_overlap += len(shared)
                if kappa is not None:
                    dim_kappa_sum += kappa * len(shared)
                dim_agree_sum += exact * len(shared)

        per_dimension[dim] = {
            "pairs": dim_pairs,
            "mean_kappa": round(dim_kappa_sum / dim_overlap, 3) if dim_overlap else None,
            "mean_percent_agreement": round(dim_agree_sum / dim_overlap * 100, 1)
            if dim_overlap
            else None,
        }
        pair_count_total += len(dim_pairs)
        kappa_weighted_sum += dim_kappa_sum
        agree_weighted_sum += dim_agree_sum
        overlap_total += dim_overlap

    return {
        "raters": raters,
        "has_overlap": overlap_total > 0,
        "overall_mean_kappa": round(kappa_weighted_sum / overlap_total, 3)
        if overlap_total
        else None,
        "overall_percent_agreement": round(agree_weighted_sum / overlap_total * 100, 1)
        if overlap_total
        else None,
        "per_dimension": per_dimension,
        "interpretation": _interpret(
            kappa_weighted_sum / overlap_total if overlap_total else None
        ),
    }


def _interpret(kappa: float | None) -> str:
    if kappa is None:
        return "Not enough overlapping ratings from multiple reviewers yet."
    if kappa < 0:
        return "Less than chance agreement"
    if kappa < 0.2:
        return "Slight agreement"
    if kappa < 0.4:
        return "Fair agreement"
    if kappa < 0.6:
        return "Moderate agreement"
    if kappa < 0.8:
        return "Substantial agreement"
    return "Almost perfect agreement"
