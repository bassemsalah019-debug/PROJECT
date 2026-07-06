"""FastAPI application factory for FaultLens.

Wires middleware (CORS, secure headers), structured logging, and routers. The
heavy ML imports live only in the worker process — this web process stays light
and fast to boot.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from faultlens_api import __version__
from faultlens_api.api.routes import audit, auth, health, inspections, users
from faultlens_api.core.config import Settings, get_settings
from faultlens_api.core.logging import configure_logging, get_logger


class SecureHeadersMiddleware(BaseHTTPMiddleware):
    """Attach a baseline set of security headers to every response."""

    async def dispatch(self, request: Request, call_next) -> Response:  # noqa: ANN001
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        return response


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = get_settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    log = get_logger("faultlens.startup")

    # Initialise the database (dev convenience) and seed the bootstrap admin.
    if settings.auto_create_tables:
        from faultlens_api.db.base import SessionLocal, create_all
        from faultlens_api.services.auth_service import AuthService

        try:
            await create_all()
            async with SessionLocal() as session:
                await AuthService(session).ensure_seed_admin(
                    email=settings.first_admin_email,
                    password=settings.first_admin_password,
                )
            log.info("db_ready", seeded_admin=settings.first_admin_email)
        except Exception as exc:  # noqa: BLE001 — surface but don't crash boot
            log.error("db_init_failed", error=str(exc))

    log.info(
        "starting",
        service=settings.app_name,
        version=__version__,
        environment=settings.environment,
        checkpoint=str(settings.model_checkpoint),
        checkpoint_present=settings.model_checkpoint.exists(),
    )
    yield
    log.info("shutting_down", service=settings.app_name)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level, json_logs=settings.is_production)

    app = FastAPI(
        title=f"{settings.app_name} API",
        version=__version__,
        description=(
            "Async inference API for 3D seismic fault detection. Wraps the "
            "FaultSeg3D 3D U-Net behind a job queue; never blocks the request."
        ),
        docs_url="/docs",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(SecureHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers — health is unversioned; feature routers mount under /api/v1.
    app.include_router(health.router)
    v1 = settings.api_v1_prefix
    app.include_router(auth.router, prefix=v1)
    app.include_router(inspections.router, prefix=v1)
    app.include_router(users.router, prefix=v1)
    app.include_router(audit.router, prefix=v1)

    return app


app = create_app()
