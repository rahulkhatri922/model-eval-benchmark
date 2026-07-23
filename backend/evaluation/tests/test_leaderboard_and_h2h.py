import pytest

pytestmark = pytest.mark.django_db


def test_leaderboard_ranks_models(api, rated_setup):
    resp = api.get("/api/leaderboard/")
    assert resp.status_code == 200
    models = resp.data["models"]
    assert models[0]["model_name"] == "gpt-4"
    assert models[0]["rank"] == 1
    assert models[0]["overall"] > models[1]["overall"]
    assert models[0]["num_responses_rated"] == 2
    assert set(models[0]["dimensions"]) == set(resp.data["dimensions"])


def test_leaderboard_filtered_by_difficulty(api, rated_setup):
    resp = api.get("/api/leaderboard/?difficulty=hard")
    # only the hard task counts -> one rated response per model
    assert all(m["num_responses_rated"] == 1 for m in resp.data["models"])


def test_leaderboard_empty(api):
    resp = api.get("/api/leaderboard/")
    assert resp.data["models"] == []


def test_head_to_head(api, rated_setup):
    resp = api.get("/api/head-to-head/?model_a=gpt-4&model_b=gpt-3.5")
    assert resp.status_code == 200
    assert resp.data["compared_tasks"] == 2
    assert resp.data["wins_a"] == 2
    assert resp.data["wins_b"] == 0
    assert resp.data["win_rate_a"] == 100.0


def test_head_to_head_requires_both_models(api):
    resp = api.get("/api/head-to-head/?model_a=gpt-4")
    assert resp.status_code == 400


def test_head_to_head_margin_creates_ties(api, rated_setup):
    # a wide margin makes every task a tie
    resp = api.get("/api/head-to-head/?model_a=gpt-4&model_b=gpt-3.5&margin=5")
    assert resp.data["ties"] == 2
    assert resp.data["wins_a"] == 0
