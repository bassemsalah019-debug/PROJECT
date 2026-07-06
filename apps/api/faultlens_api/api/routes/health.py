"""Health & readiness endpoints.

- `GET /health`  — liveness: the process is up.
- `GET /health/ready` — readiness: dependencies (Redis, model checkpoint) are
  reachable. Used by Docker/orchestrators before routing traffic.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from faultlens_api import __version__
from faultlens_api.core.config import get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str


class ReadinessCheck(BaseModel):
    name: str
    ok: bool
    detail: str | None = None


class ReadinessResponse(BaseModel):
    ready: bool
    checks: list[ReadinessCheck]


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=__version__,
        environment=settings.environment,
    )


@router.get("/health/ready", response_model=ReadinessResponse, summary="Readiness probe")
async def readiness() -> ReadinessResponse:
    """Check that core dependencies are present.

    Redis connectivity is checked lazily so the API still starts (and reports
    *not ready*) when Redis is down, rather than crashing. The DB check is added
    in M2 once the engine exists.
    """
    settings = get_settings()
    checks: list[ReadinessCheck] = []

    # Model checkpoint present on disk?
    ckpt = settings.model_checkpoint
    checks.append(
        ReadinessCheck(
            name="model_checkpoint",
            ok=ckpt.exists(),
            detail=str(ckpt) if ckpt.exists() else f"missing: {ckpt}",
        )
    )

    # Redis reachable? (import locally so a missing redis package degrades gracefully)
    try:
        import redis as redis_lib

        client = redis_lib.from_url(settings.redis_url, socket_connect_timeout=1)
        client.ping()
        checks.append(ReadinessCheck(name="redis", ok=True))
    except Exception as exc:  # noqa: BLE001 — readiness must never raise
        checks.append(ReadinessCheck(name="redis", ok=False, detail=str(exc)))

    return ReadinessResponse(ready=all(c.ok for c in checks), checks=checks)
