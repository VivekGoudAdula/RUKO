"""
RUKO Backend — Application lifespan management.

Startup:
  1. Configure structured logging.
  2. Initialize SQLite database engine & run Alembic migrations.
  3. Initialize or load installation secret key (failing safely if missing for existing DB).
  4. Run lightweight startup cleanup of expired sessions/invites.
  5. Log application identity and runtime mode.

Shutdown:
  1. Dispose database engine cleanly.
  2. Emit shutdown log.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app import SERVICE_NAME, VERSION
from app.core.config import settings
from app.core.features import is_phase3_enabled
from app.core.logging import configure_logging, get_logger
from app.database.migrations import run_startup_migrations
from app.database.session import (
    dispose_database_engine,
    get_session_factory,
    init_database_engine,
)
from app.guardian.engine import guardian_engine
from app.interrupt.engine import interrupt_engine
from app.maintenance.cleanup import run_startup_cleanup
from app.rescue.evidence_collector import evidence_collector
from app.security.installation_keys import init_installation_key
from app.sense.engine import sense_engine
from app.takeover.engine import takeover_engine
from app.voice.model_manager import model_manager
from fastapi import FastAPI
from sqlalchemy import text


def _database_has_keyed_records(engine_session_factory: object) -> bool:
    """Check if an existing database already holds records depending on installation key."""
    factory = get_session_factory()
    with factory() as db:
        contacts_count = db.execute(text("SELECT COUNT(*) FROM trusted_contacts")).scalar_one()
        invites_count = db.execute(text("SELECT COUNT(*) FROM pairing_invites")).scalar_one()
        return bool(contacts_count or invites_count)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""
    configure_logging(
        level=settings.ruko_log_level.value,
        fmt=settings.ruko_log_format.value,
    )
    logger = get_logger(__name__)

    engine = init_database_engine()
    run_startup_migrations(engine)

    has_records = _database_has_keyed_records(get_session_factory())
    init_installation_key(fail_if_db_has_records=has_records)

    with get_session_factory()() as db:
        cleanup_stats = run_startup_cleanup(db)

    logger.info(
        "application_startup",
        extra={
            "service": SERVICE_NAME,
            "version": VERSION,
            "mode": settings.ruko_mode.value,
            "host": settings.ruko_host,
            "port": settings.ruko_port,
            "api_docs": settings.ruko_enable_api_docs,
            "cleanup": cleanup_stats,
        },
    )

    app.state.version = VERSION
    app.state.mode = settings.ruko_mode.value
    app.state.database_ready = True

    sense_engine.start()
    interrupt_engine.start()
    if is_phase3_enabled():
        guardian_engine.start()
        takeover_engine.start()
    evidence_collector.start()
    if settings.ruko_stt_eager_load:
        model_manager.start_background_load()

    yield

    evidence_collector.stop()
    takeover_engine.stop()
    guardian_engine.stop()
    interrupt_engine.stop()
    sense_engine.stop()
    dispose_database_engine()
    logger.info(
        "application_shutdown",
        extra={"service": SERVICE_NAME, "version": VERSION},
    )
