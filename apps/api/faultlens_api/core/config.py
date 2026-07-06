"""Application configuration.

All settings are environment-driven (12-factor) via pydantic-settings, with
sensible local-development defaults so the API runs out of the box. Paths into
the ML core are resolved relative to the repository root so the worker can find
the checkpoint and reuse `src/` without any code changes.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# apps/api/faultlens_api/core/config.py  ->  parents[4] == repository root
REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Typed application settings, loaded from the environment / `.env`."""

    model_config = SettingsConfigDict(
        env_prefix="FAULTLENS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_name: str = "FaultLens"
    environment: str = "development"  # development | staging | production
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    # --- CORS (frontend origins allowed to call the API) ---
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    # --- Infrastructure ---
    redis_url: str = "redis://localhost:6379/0"
    # Host port 5544 avoids clashing with a native PostgreSQL on 5432. The
    # containerised API overrides this with postgres:5432 via compose env.
    database_url: str = (
        "postgresql+asyncpg://faultlens:faultlens@localhost:5544/faultlens"
    )

    # --- ML core integration (resolved against the repo root) ---
    repo_root: Path = REPO_ROOT
    model_checkpoint: Path = REPO_ROOT / "outputs" / "checkpoints" / "best_model.pth"
    model_config_path: Path = REPO_ROOT / "configs" / "default.yaml"

    # --- Storage for uploads + job artifacts (volumes, figures, reports) ---
    storage_dir: Path = REPO_ROOT / "apps" / "api" / "storage"

    # --- Upload / job limits ---
    max_upload_mb: int = 2048  # cap on a single uploaded volume (SEG-Y can be large)
    job_timeout_seconds: int = 1800  # hard ceiling per inference job
    artifact_ttl_hours: int = 72  # results auto-expire to reclaim disk

    # --- Auth / JWT ---
    jwt_secret_key: str = "dev-insecure-change-me"  # MUST be overridden in production
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Seed account created on first startup if no users exist.
    # NB: use a real TLD — email-validator rejects reserved domains like `.local`.
    first_admin_email: str = "admin@faultlens.io"
    first_admin_password: str = "admin12345"

    # Create tables on startup in development (Alembic owns prod schema).
    auto_create_tables: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_csv(cls, v: object) -> object:
        """Allow CORS origins as a comma-separated env string."""
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return the cached singleton settings instance."""
    return Settings()
