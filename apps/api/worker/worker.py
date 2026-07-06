"""RQ worker entrypoint.

Run NATIVELY in the repo's PyTorch/CUDA environment (so the GPU is directly
accessible), from the repo root or apps/api:

    python -m worker.worker

This starts a single worker bound to the inference queue. Concurrency is 1 by
design — one local GPU, model loaded once, jobs processed serially.
"""

from __future__ import annotations

import worker.bootstrap  # noqa: F401  — make `src` / `faultlens_api` importable

from rq import SimpleWorker, Worker

from faultlens_api.core.config import get_settings
from faultlens_api.core.logging import configure_logging, get_logger
from worker.queue import INFERENCE_QUEUE, get_redis


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, json_logs=settings.is_production)
    log = get_logger("faultlens.worker")

    connection = get_redis()
    # SimpleWorker avoids fork on Windows (os.fork is unavailable); the standard
    # forking Worker is used on POSIX for isolation between jobs.
    worker_cls = SimpleWorker if not _supports_fork() else Worker
    log.info("worker_starting", queue=INFERENCE_QUEUE, worker=worker_cls.__name__)

    worker = worker_cls([INFERENCE_QUEUE], connection=connection)
    worker.work(with_scheduler=True)


def _supports_fork() -> bool:
    import os

    return hasattr(os, "fork")


if __name__ == "__main__":
    main()
