import pytest

from evaluation.models import HumanRating, ModelResponse

pytestmark = pytest.mark.django_db


def test_run_dispatches_to_all_models(api, task, settings):
    resp = api.post(f"/api/tasks/{task.id}/run/")
    assert resp.status_code == 201
    assert resp.data["mode"] == "mock"
    names = {r["model_name"] for r in resp.data["responses"]}
    assert names == {c["name"] for c in settings.MODEL_REGISTRY}
    # each mock response carries latency + a token estimate
    assert all(r["latency_ms"] > 0 and r["token_count"] > 0 for r in resp.data["responses"])


def test_rerun_replaces_previous_responses(api, task):
    api.post(f"/api/tasks/{task.id}/run/")
    first_ids = set(ModelResponse.objects.values_list("id", flat=True))
    api.post(f"/api/tasks/{task.id}/run/")
    second_ids = set(ModelResponse.objects.values_list("id", flat=True))
    assert first_ids.isdisjoint(second_ids)
    assert ModelResponse.objects.count() == len(first_ids)


def test_rate_response(api, task):
    api.post(f"/api/tasks/{task.id}/run/")
    response = ModelResponse.objects.first()
    payload = {
        "rated_by": "alice",
        "accuracy": 5,
        "coherence": 4,
        "completeness": 5,
        "helpfulness": 4,
        "notes": "solid",
    }
    resp = api.post(f"/api/responses/{response.id}/rate/", payload, format="json")
    assert resp.status_code == 201
    assert resp.data["overall"] == pytest.approx(4.5)
    assert HumanRating.objects.count() == 1


def test_rating_is_upserted_per_reviewer(api, task):
    api.post(f"/api/tasks/{task.id}/run/")
    response = ModelResponse.objects.first()
    base = {"rated_by": "alice", "coherence": 3, "completeness": 3, "helpfulness": 3}
    api.post(f"/api/responses/{response.id}/rate/", {**base, "accuracy": 2}, format="json")
    api.post(f"/api/responses/{response.id}/rate/", {**base, "accuracy": 5}, format="json")
    assert HumanRating.objects.count() == 1
    assert HumanRating.objects.first().scores["accuracy"] == 5


def test_rating_rejects_out_of_range(api, task):
    api.post(f"/api/tasks/{task.id}/run/")
    response = ModelResponse.objects.first()
    bad = {"rated_by": "x", "accuracy": 9, "coherence": 3, "completeness": 3, "helpfulness": 3}
    resp = api.post(f"/api/responses/{response.id}/rate/", bad, format="json")
    assert resp.status_code == 400
    assert "accuracy" in resp.data


def test_rate_missing_response_404(api):
    resp = api.post(
        "/api/responses/9999/rate/",
        {"accuracy": 3, "coherence": 3, "completeness": 3, "helpfulness": 3},
        format="json",
    )
    assert resp.status_code == 404
