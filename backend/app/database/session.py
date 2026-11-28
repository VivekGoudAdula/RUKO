"""
RUKO Database — Session factory and FastAPI dependency.
"""

from __future__ import annotations

from collections.abc import Generator

from app.core.config import settings
from app.database.engine import build_engine
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None


def init_database_engine(
    database_url: str | None = None,
    busy_timeout_ms: int | None = None,
) -> Engine:
    """Initialize or replace the active SQLAlchemy engine and session factory."""
    global _engine, _SessionFactory
    if _engine is not None:
        _engine.dispose()

    url = database_url or settings.ruko_database_url
    timeout = busy_timeout_ms or settings.ruko_database_busy_timeout_ms
    _engine = build_engine(url, busy_timeout_ms=timeout)
    _SessionFactory = sessionmaker(
        bind=_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    return _engine


def get_engine() -> Engine:
    """Return the active SQLAlchemy engine, initializing lazily if needed."""
    if _engine is None:
        return init_database_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the active sessionmaker."""
    if _SessionFactory is None:
        init_database_engine()
    assert _SessionFactory is not None
    return _SessionFactory


def dispose_database_engine() -> None:
    """Dispose the active engine on application shutdown."""
    global _engine, _SessionFactory
    if _engine is not None:
        _engine.dispose()
        _engine = None
        _SessionFactory = None


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency yielding a transactional SQLAlchemy Session.

    Rolls back automatically on unhandled exceptions and closes cleanly.
    """
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
