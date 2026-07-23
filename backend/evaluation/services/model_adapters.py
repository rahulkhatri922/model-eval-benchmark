"""Pluggable model adapters.

Each adapter turns an ``EvalTask`` prompt into a ``GenerationResult``. Real
providers (OpenAI, Anthropic) are used when their API key is configured;
otherwise a deterministic **mock adapter** produces model-specific, reproducible
answers so the whole app can be run, demoed, and tested with no API keys.

The mock is intentionally varied *per model* — GPT-4 writes longer, more
structured answers than GPT-3.5, and Claude has its own voice — so that human
ratings differ across models and the leaderboard is meaningful in offline mode.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

from django.conf import settings


@dataclass
class GenerationResult:
    model_name: str
    response_text: str
    latency_ms: int
    token_count: int
    is_error: bool = False


def _seed(*parts: str) -> int:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def _approx_tokens(text: str) -> int:
    # Cheap, provider-agnostic token estimate (~4 chars/token).
    return max(1, len(text) // 4)


# --- Mock adapter -------------------------------------------------------

# Per-model "personality" knobs that shape the deterministic mock output.
_MOCK_PROFILES = {
    "gpt-4": {"verbosity": 3, "opener": "Here is a thorough, structured answer:"},
    "gpt-3.5": {"verbosity": 1, "opener": "Sure — here's a quick answer:"},
    "claude": {"verbosity": 2, "opener": "Happy to help. Let me work through it:"},
}

_CATEGORY_BODY = {
    "coding": [
        "Approach: break the problem into parsing, core logic, and edge cases.",
        "```python\ndef solve(data):\n    # handle the base case first\n    if not data:\n        return []\n    return sorted(data)\n```",
        "Complexity: O(n log n) time, O(n) space. Watch for empty input and duplicates.",
    ],
    "writing": [
        "Opening: set the scene with a concrete, sensory detail.",
        "Middle: develop tension by contrasting expectation with what actually happens.",
        "Close: land on a single resonant image rather than an explicit moral.",
    ],
    "reasoning": [
        "Step 1: restate the question and list the known constraints.",
        "Step 2: eliminate options that violate a constraint.",
        "Step 3: the remaining candidate satisfies every condition, so it is the answer.",
    ],
    "factual": [
        "The short answer is the well-established consensus view.",
        "Key supporting facts: dates, named entities, and the causal mechanism.",
        "Caveat: sources differ on the finer details, so treat specifics with care.",
    ],
}


def mock_generate(model_name: str, task) -> GenerationResult:
    profile = _MOCK_PROFILES.get(model_name, {"verbosity": 2, "opener": "Answer:"})
    body = _CATEGORY_BODY.get(task.category, _CATEGORY_BODY["reasoning"])
    lines = [profile["opener"], ""]
    lines.extend(body[: profile["verbosity"] + 1])
    if task.expected_output and model_name == "gpt-4":
        lines.append("")
        lines.append("This aligns with the expected result for the task.")
    text = "\n".join(lines)

    seed = _seed(model_name, task.prompt_text, str(task.id))
    # Deterministic but model-differentiated latency (GPT-4 slower, GPT-3.5 fast).
    base = {"gpt-4": 1400, "gpt-3.5": 500, "claude": 900}.get(model_name, 800)
    latency = base + (seed % 600)
    return GenerationResult(
        model_name=model_name,
        response_text=text,
        latency_ms=latency,
        token_count=_approx_tokens(text),
    )


# --- Real providers -----------------------------------------------------


def _openai_generate(conf: dict, task) -> GenerationResult:
    from openai import OpenAI  # imported lazily so the dep is optional

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    started = time.perf_counter()
    completion = client.chat.completions.create(
        model=conf["model"],
        messages=[{"role": "user", "content": task.prompt_text}],
        temperature=0.7,
    )
    latency = int((time.perf_counter() - started) * 1000)
    text = completion.choices[0].message.content or ""
    usage = getattr(completion, "usage", None)
    tokens = getattr(usage, "total_tokens", None) or _approx_tokens(text)
    return GenerationResult(conf["name"], text, latency, tokens)


def _anthropic_generate(conf: dict, task) -> GenerationResult:
    from anthropic import Anthropic  # imported lazily

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    started = time.perf_counter()
    message = client.messages.create(
        model=conf["model"],
        max_tokens=1024,
        messages=[{"role": "user", "content": task.prompt_text}],
    )
    latency = int((time.perf_counter() - started) * 1000)
    text = "".join(block.text for block in message.content if block.type == "text")
    usage = getattr(message, "usage", None)
    tokens = (
        (getattr(usage, "input_tokens", 0) + getattr(usage, "output_tokens", 0))
        if usage
        else _approx_tokens(text)
    )
    return GenerationResult(conf["name"], text, latency, tokens)


def _provider_is_live(provider: str) -> bool:
    if settings.FORCE_MOCK:
        return False
    if provider == "openai":
        return bool(settings.OPENAI_API_KEY)
    if provider == "anthropic":
        return bool(settings.ANTHROPIC_API_KEY)
    return False


def generate(conf: dict, task) -> GenerationResult:
    """Dispatch a single (model, task) pair, falling back to mock on any error."""
    provider = conf.get("provider")
    if not _provider_is_live(provider):
        return mock_generate(conf["name"], task)
    try:
        if provider == "openai":
            return _openai_generate(conf, task)
        if provider == "anthropic":
            return _anthropic_generate(conf, task)
    except Exception:  # noqa: BLE001 — never let a provider outage break a run
        result = mock_generate(conf["name"], task)
        result.is_error = True
        return result
    return mock_generate(conf["name"], task)


def active_mode() -> str:
    """Return 'live', 'mixed', or 'mock' describing the current dispatch mode."""
    live = [c for c in settings.MODEL_REGISTRY if _provider_is_live(c["provider"])]
    if not live:
        return "mock"
    if len(live) == len(settings.MODEL_REGISTRY):
        return "live"
    return "mixed"
