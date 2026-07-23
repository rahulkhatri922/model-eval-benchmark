import pytest
from django.core.management import call_command

from evaluation.models import EvalTask, HumanRating, ModelResponse
from evaluation.services import model_adapters

pytestmark = pytest.mark.django_db


def test_mock_generate_is_deterministic_and_model_specific(task):
    a = model_adapters.mock_generate("gpt-4", task)
    b = model_adapters.mock_generate("gpt-4", task)
    c = model_adapters.mock_generate("gpt-3.5", task)
    assert a.response_text == b.response_text
    assert a.latency_ms == b.latency_ms
    # gpt-4 is configured to be more verbose than gpt-3.5
    assert len(a.response_text) > len(c.response_text)


def test_generate_falls_back_to_mock_without_keys(task, settings):
    settings.OPENAI_API_KEY = ""
    conf = {"name": "gpt-4", "provider": "openai", "model": "gpt-4o"}
    result = model_adapters.generate(conf, task)
    assert result.is_error is False
    assert result.response_text


def test_generate_handles_provider_error(task, settings, monkeypatch):
    settings.OPENAI_API_KEY = "sk-test"
    settings.FORCE_MOCK = False

    def boom(conf, task):
        raise RuntimeError("api down")

    monkeypatch.setattr(model_adapters, "_openai_generate", boom)
    conf = {"name": "gpt-4", "provider": "openai", "model": "gpt-4o"}
    result = model_adapters.generate(conf, task)
    assert result.is_error is True
    assert result.response_text  # still returns a mock body


def test_active_mode(settings):
    settings.FORCE_MOCK = True
    assert model_adapters.active_mode() == "mock"
    settings.FORCE_MOCK = False
    settings.OPENAI_API_KEY = "sk-test"
    settings.ANTHROPIC_API_KEY = ""
    assert model_adapters.active_mode() == "mixed"
    settings.ANTHROPIC_API_KEY = "sk-ant"
    assert model_adapters.active_mode() == "live"


def test_seed_command_loads_tasks():
    call_command("seed")
    assert EvalTask.objects.count() >= 15
    categories = set(EvalTask.objects.values_list("category", flat=True))
    assert categories == {"coding", "writing", "reasoning", "factual"}


def test_seed_is_idempotent():
    call_command("seed")
    count = EvalTask.objects.count()
    call_command("seed")
    assert EvalTask.objects.count() == count


def test_seed_with_demo_ratings():
    call_command("seed", "--demo-ratings")
    assert ModelResponse.objects.count() > 0
    assert HumanRating.objects.filter(rated_by="alice").exists()
    assert HumanRating.objects.filter(rated_by="bob").exists()
