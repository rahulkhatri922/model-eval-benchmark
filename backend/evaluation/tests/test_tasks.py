import pytest

from evaluation.models import EvalTask

pytestmark = pytest.mark.django_db


def test_create_task(api):
    resp = api.post(
        "/api/tasks/",
        {"prompt_text": "Sort a list.", "category": "coding", "difficulty": "easy"},
        format="json",
    )
    assert resp.status_code == 201
    assert EvalTask.objects.count() == 1
    assert resp.data["response_count"] == 0


def test_list_and_filter_tasks(api, task, hard_task):
    assert api.get("/api/tasks/").data["count"] == 2

    coding = api.get("/api/tasks/?category=coding")
    assert coding.data["count"] == 1
    assert coding.data["results"][0]["category"] == "coding"

    hard = api.get("/api/tasks/?difficulty=hard")
    assert hard.data["count"] == 1


def test_search_tasks(api, task, hard_task):
    resp = api.get("/api/tasks/?search=CAP")
    assert resp.data["count"] == 1
    assert "CAP" in resp.data["results"][0]["prompt_text"]


def test_update_and_delete_task(api, task):
    patch = api.patch(f"/api/tasks/{task.id}/", {"difficulty": "medium"}, format="json")
    assert patch.status_code == 200
    assert patch.data["difficulty"] == "medium"

    assert api.delete(f"/api/tasks/{task.id}/").status_code == 204
    assert EvalTask.objects.count() == 0
