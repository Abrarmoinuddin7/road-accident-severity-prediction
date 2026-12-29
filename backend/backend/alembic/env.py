"""Alembic environment wired to SQLAlchemy 2.0 metadata and app settings.

DATABASE_URL is loaded exclusively from app.core.config (backend/.env or OS env)
and is never stored in alembic.ini or logged.
"""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import create_engine, pool

from alembic import context

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.models  # noqa: F401 - register all ORM tables on Base.metadata
from app.core.config import get_settings
from app.core.database import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# SQLAlchemy 2.0 metadata for future autogenerate / manual migrations.
# Model modules will be imported here once Step 8D defines them.
target_metadata = Base.metadata


def _load_database_url() -> str:
    """Resolve and validate DATABASE_URL without writing it into alembic.ini."""
    return get_settings().require_database_url()


def run_migrations_offline() -> None:
    """Configure offline SQL generation without connecting to a database."""
    url = _load_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Configure online migrations (only connects when Alembic upgrade/downgrade runs)."""
    url = _load_database_url()
    connectable = create_engine(url, poolclass=pool.NullPool, echo=False)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
