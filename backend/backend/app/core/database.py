"""SQLAlchemy 2.0 lazy database engine, sessionmaker, Base, and session dependency.

Importing this module never opens a database connection or runs DDL/create_all().
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base class shared by all SQLAlchemy 2.0 ORM models."""


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Create and return the shared SQLAlchemy Engine on first use.

    Pool settings are tuned for Supabase PostgreSQL Session Pooler (port 5432)
    while preserving sslmode and all TLS parameters from DATABASE_URL.
    """
    global _engine
    if _engine is None:
        settings = get_settings()
        database_url = settings.require_database_url()
        _engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_recycle=settings.DB_POOL_RECYCLE_SECONDS,
            echo=False,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Create and return the shared sessionmaker bound to the lazy Engine."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session for FastAPI route dependencies."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def dispose_engine() -> None:
    """Dispose the shared Engine and reset cached factory state."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
