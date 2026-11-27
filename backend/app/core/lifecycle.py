"""
RUKO Backend — Application lifespan management.

Handles startup and shutdown events via FastAPI's lifespan context manager.
Heavy ML models and external service clients are intentionally excluded
from Module 00 startup.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app import SERVICE_NAME, VERSION
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Manage application startup and shutdown.

    Startup:
      1. Configure logging.
      2. Log application identity and runtime mode.
      3. Register core application state.

    Shutdown:
      1. Release resources (none in Module 00).
      2. Emit shutdown log.
    """
    # --- Startup ---------------------------------------------------
    configure_logging(
        level=settings.ruko_log_level.value,
        fmt=settings.ruko_log_format.value,
    )

    logger = get_logger(__name__)

    logger.info(
        "application_startup",
        extra={
            "service": SERVICE_NAME,
            "version": VERSION,
            "mode": settings.ruko_mode.value,
            "host": settings.ruko_host,
            "port": settings.ruko_port,
            "api_docs": settings.ruko_enable_api_docs,
        },
    )

    # Store lightweight state on the app instance for use in routes.
    app.state.version = VERSION
    app.state.mode = settings.ruko_mode.value

    yield

    # --- Shutdown --------------------------------------------------
    logger.info(
        "application_shutdown",
        extra={"service": SERVICE_NAME, "version": VERSION},
    )
