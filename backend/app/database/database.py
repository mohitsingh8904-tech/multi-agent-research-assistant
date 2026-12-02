"""
Database connection management.
Supports PostgreSQL (primary) and SQLite (fallback).
Uses async SQLAlchemy with connection pooling.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.database.models import Base

logger = logging.getLogger(__name__)

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker | None = None


def _build_engine(db_url: str) -> AsyncEngine:
    """Create an async engine with appropriate settings for the dialect."""
    is_sqlite = db_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    pool_kwargs = (
        {"pool_size": 5, "max_overflow": 10, "pool_pre_ping": True}
        if not is_sqlite
        else {}
    )
    return create_async_engine(
        db_url,
        connect_args=connect_args,
        echo=settings.app_env == "development",
        **pool_kwargs,
    )


async def init_db() -> None:
    """Initialize the database engine and create all tables."""
    global _engine, _session_factory

    # Try PostgreSQL first, fall back to SQLite
    db_url = settings.database_url
    if db_url.startswith("postgresql"):
        try:
            _engine = _build_engine(db_url)
            async with _engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("Connected to PostgreSQL: %s", db_url.split("@")[-1])
        except Exception as exc:
            logger.warning(
                "PostgreSQL unavailable (%s). Falling back to SQLite.", exc
            )
            _engine = None

    if _engine is None:
        sqlite_url = settings.sqlite_url
        _engine = _build_engine(sqlite_url)
        async with _engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Connected to SQLite: %s", sqlite_url)

    _session_factory = async_sessionmaker(
        _engine, class_=AsyncSession, expire_on_commit=False
    )
    logger.info("Database initialized successfully.")


async def close_db() -> None:
    """Close the database engine."""
    global _engine
    if _engine:
        await _engine.dispose()
        _engine = None
        logger.info("Database connection closed.")


def get_session_factory() -> async_sessionmaker:
    if _session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _session_factory


@asynccontextmanager
async def get_session_ctx() -> AsyncGenerator[AsyncSession, None]:
    """Context manager for a database session (for non-FastAPI usage)."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that provides a database session."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
