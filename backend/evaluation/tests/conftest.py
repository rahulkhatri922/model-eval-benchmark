import pytest
from rest_framework.test import APIClient

from evaluation.models import EvalTask, HumanRating, ModelResponse


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def task(db):
    return EvalTask.objects.create(
        prompt_text="Reverse a string in Python.",
        category="coding",
        difficulty="easy",
        expected_output="s[::-1]",
    )


@pytest.fixture
def hard_task(db):
    return EvalTask.objects.create(
        prompt_text="Prove the CAP theorem.",
        category="factual",
        difficulty="hard",
    )


def make_rating(response, rater, **scores):
    base = {"accuracy": 4, "coherence": 4, "completeness": 4, "helpfulness": 4}
    base.update(scores)
    return HumanRating.objects.create(response=response, rated_by=rater, scores=base)


@pytest.fixture
def rated_setup(db, task, hard_task):
    """Two models, each with a response on two tasks, rated by two reviewers."""
    data = {}
    for t in (task, hard_task):
        for model in ("gpt-4", "gpt-3.5"):
            resp = ModelResponse.objects.create(
                task=t, model_name=model, response_text="x", latency_ms=100, token_count=10
            )
            data[(t.id, model)] = resp
            # gpt-4 scores higher than gpt-3.5; alice and bob mostly agree.
            hi = 5 if model == "gpt-4" else 3
            make_rating(resp, "alice", accuracy=hi, coherence=hi, completeness=hi, helpfulness=hi)
            make_rating(resp, "bob", accuracy=hi, coherence=hi, completeness=hi - 1 if hi > 1 else 1, helpfulness=hi)
    return data
