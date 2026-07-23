"""Parallel dispatch of a task to every configured model."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from django.conf import settings
from django.db import transaction

from ..models import ModelResponse
from . import model_adapters


def run_task(task) -> list[ModelResponse]:
    """Send ``task`` to all registered models in parallel and persist responses.

    Network calls fan out across a thread pool; database writes happen back on
    the calling thread inside a single transaction so the ORM session stays
    single-threaded. Re-running a task replaces its previous responses (and, by
    cascade, their ratings) so the run reflects the latest model outputs.
    """
    registry = settings.MODEL_REGISTRY
    with ThreadPoolExecutor(max_workers=max(1, len(registry))) as pool:
        results = list(pool.map(lambda conf: model_adapters.generate(conf, task), registry))

    with transaction.atomic():
        ModelResponse.objects.filter(task=task).delete()
        created = [
            ModelResponse.objects.create(
                task=task,
                model_name=r.model_name,
                response_text=r.response_text,
                latency_ms=r.latency_ms,
                token_count=r.token_count,
                is_error=r.is_error,
            )
            for r in results
        ]
    return created
