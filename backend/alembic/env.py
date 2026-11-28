"""RUKO Alembic migration environment."""

from __future__ import annotations

import app.database.models  # noqa: F401 — ensure all ORM models are registered on Base.metadata
from alembic import context
from app.core.config import settings
from app.database.base import Base
from app.database.engine import build_engine

config = context.config
target_metadata = Base.metadata


def get_database_url() -> str:
    """Resolve URL from Alembic x-arg, config, or centralized settings."""
    x_args = context.get_x_argument(as_dictionary=True)
    if "db_url" in x_args:
        return str(x_args["db_url"])
    configured = config.get_main_option("sqlalchemy.url")
    if configured:
        return configured
    return settings.ruko_database_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = config.attributes.get("connection")
    if connectable is not None:
        context.configure(
            connection=connectable,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = build_engine(
        get_database_url(),
        busy_timeout_ms=settings.ruko_database_busy_timeout_ms,
    )
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
