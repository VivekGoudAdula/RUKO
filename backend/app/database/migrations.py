"""
RUKO Database — Programmatic Alembic migration runner.

Ensures schema initialization on startup uses Alembic as the authoritative
migration mechanism and is safe/idempotent across repeated restarts.
"""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from app.core.config import settings
from sqlalchemy import Engine

_ALEMBIC_INI_PATH = Path(__file__).resolve().parent.parent.parent / "alembic.ini"
_ALEMBIC_SCRIPT_LOCATION = Path(__file__).resolve().parent.parent.parent / "alembic"


def run_startup_migrations(engine: Engine, database_url: str | None = None) -> None:
    """Run `alembic upgrade head` against the provided SQLAlchemy engine."""
    cfg = Config(str(_ALEMBIC_INI_PATH))
    cfg.set_main_option("script_location", str(_ALEMBIC_SCRIPT_LOCATION))
    cfg.set_main_option("sqlalchemy.url", database_url or settings.ruko_database_url)

    with engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
