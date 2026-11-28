"""
RUKO Database — SQLAlchemy engine configuration for SQLite.

Enforces foreign keys on every connection, configures busy timeout,
and enables WAL mode for file-backed SQLite databases.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.pool import StaticPool


def _is_sqlite_memory(database_url: str) -> bool:
    return database_url in ("sqlite://", "sqlite:///:memory:")


def ensure_sqlite_directory(database_url: str) -> Path | None:
    """Create parent directory for a file-backed SQLite database if needed."""
    if not database_url.startswith("sqlite:///") or _is_sqlite_memory(database_url):
        return None
    raw_path = database_url.removeprefix("sqlite:///")
    db_path = Path(raw_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


def build_engine(database_url: str, busy_timeout_ms: int = 5000) -> Engine:
    """
    Create a configured synchronous SQLAlchemy Engine.

    - SQLite enforces `PRAGMA foreign_keys = ON` and `busy_timeout`.
    - File-backed SQLite enables `PRAGMA journal_mode = WAL`.
    - In-memory SQLite uses StaticPool so connections share the same DB.
    """
    ensure_sqlite_directory(database_url)

    is_sqlite = database_url.startswith("sqlite")
    is_memory = _is_sqlite_memory(database_url)

    kwargs: dict[str, Any] = {
        "echo": False,
        "future": True,
    }
    if is_sqlite:
        kwargs["connect_args"] = {"check_same_thread": False}
    if is_memory:
        kwargs["poolclass"] = StaticPool

    engine = create_engine(database_url, **kwargs)

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
            if not is_memory:
                cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine
