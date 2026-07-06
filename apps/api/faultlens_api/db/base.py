"""Async SQLAlchemy engine, session factory, and declarative base.

Uses SQLAlchemy 2.0 async (asyncpg). A FastAPI dependency yields a session per
request; the engine/sessionmaker are process-wide singletons.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from faultlens_api.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


_settings = get_settings()
engine = create_async_engine(
    _settings.database_url,
    echo=False,
    pool_pre_ping=True,
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: yield a request-scoped async session."""
    async with SessionLocal() as session:
        yield session


async def create_all() -> None:
    """Create tables from metadata (development convenience; prod uses Alembic)."""
    # Import models so they register on Base.metadata before create_all.
    from faultlens_api.db import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
