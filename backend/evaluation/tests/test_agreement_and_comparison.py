import pytest

from evaluation.services.agreement import cohens_kappa

pytestmark = pytest.mark.django_db


def test_cohens_kappa_perfect():
    assert cohens_kappa([1, 2, 3, 4], [1, 2, 3, 4]) == 1.0


def test_cohens_kappa_single_category_identical():
    assert cohens_kappa([3, 3, 3], [3, 3, 3]) == 1.0


def test_cohens_kappa_mismatched_lengths():
    assert cohens_kappa([1, 2], [1]) is None


def test_cohens_kappa_partial():
    k = cohens_kappa([5, 5, 3, 3], [5, 5, 3, 4])
    assert k is not None and 0 < k < 1


def test_agreement_endpoint(api, rated_setup):
    resp = api.get("/api/stats/inter-rater-agreement/")
    assert resp.status_code == 200
    assert set(resp.data["raters"]) == {"alice", "bob"}
    assert resp.data["has_overlap"] is True
    assert resp.data["overall_percent_agreement"] is not None
    assert "accuracy" in resp.data["per_dimension"]
    assert isinstance(resp.data["interpretation"], str)


def test_agreement_endpoint_no_data(api):
    resp = api.get("/api/stats/inter-rater-agreement/")
    assert resp.data["has_overlap"] is False
    assert resp.data["overall_mean_kappa"] is None


def test_comparison_endpoint(api, rated_setup, task):
    resp = api.get(f"/api/tasks/{task.id}/comparison/")
    assert resp.status_code == 200
    assert len(resp.data["responses"]) == 2
    first = resp.data["responses"][0]
    assert "summary" in first
    assert first["summary"]["num_ratings"] == 2
    assert set(first["summary"]["dimensions"]) == {
        "accuracy",
        "coherence",
        "completeness",
        "helpfulness",
    }


def test_models_and_health(api):
    models = api.get("/api/models/")
    assert models.data["mode"] == "mock"
    assert "gpt-4" in models.data["models"]
    assert api.get("/api/health/").data["status"] == "ok"
