"""Shared Redis connection + RQ queue factory.

Imported by BOTH the API (to enqueue jobs) and the worker (to consume them), so
the queue name and connection settings live in exactly one place.
"""

from __future__ import annotations

import redis
from rq import Queue

from faultlens_api.core.config import get_settings

INFERENCE_QUEUE = "faultlens:inference"


def get_redis() -> redis.Redis:
    """Return a Redis client built from settings."""
    settings = get_settings()
    return redis.from_url(settings.redis_url)


def get_inference_queue() -> Queue:
    """Return the RQ queue used for inference jobs.

    Concurrency is 1 by design: a single worker bound to the single local GPU
    processes jobs serially with the model loaded once.
    """
    settings = get_settings()
    return Queue(
        INFERENCE_QUEUE,
        connection=get_redis(),
        default_timeout=settings.job_timeout_seconds,
    )
