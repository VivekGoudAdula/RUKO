"""
RUKO Backend — Centralized structured logging setup.

Supports human-readable text format for development and
structured JSON format for production or log aggregation.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Any


class _JsonFormatter(logging.Formatter):
    """
    Emit each log record as a single-line JSON object.

    Fields included:
        timestamp   — ISO 8601 UTC
        level       — severity string
        service     — fixed service identifier
        event       — the log message
        logger      — originating logger name
        **extra     — any extra fields attached to the record
    """

    SERVICE = "ruko-api"

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S") + "Z",
            "level": record.levelname,
            "service": self.SERVICE,
            "event": record.getMessage(),
            "logger": record.name,
        }

        # Propagate extra fields added via logger.info("msg", extra={...})
        for key, value in record.__dict__.items():
            if key not in {
                "args",
                "asctime",
                "created",
                "exc_info",
                "exc_text",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "message",
                "module",
                "msecs",
                "msg",
                "name",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "stack_info",
                "taskName",
                "thread",
                "threadName",
            }:
                payload[key] = value

        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


class _TextFormatter(logging.Formatter):
    """Human-readable formatter for local development."""

    FORMAT = "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s"
    DATE_FORMAT = "%H:%M:%S"

    def __init__(self) -> None:
        super().__init__(fmt=self.FORMAT, datefmt=self.DATE_FORMAT)


def configure_logging(level: str = "INFO", fmt: str = "json") -> None:
    """
    Configure the root logger once at application startup.

    Args:
        level: Logging level string (e.g., "INFO").
        fmt:   "json" for structured output, "text" for human-readable.
    """
    root = logging.getLogger()
    root.setLevel(level.upper())

    # Remove any handlers added by libraries before our setup.
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    formatter: logging.Formatter = _JsonFormatter() if fmt.lower() == "json" else _TextFormatter()
    handler.setFormatter(formatter)
    root.addHandler(handler)

    # Silence overly verbose third-party loggers.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("watchfiles").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger for a module."""
    return logging.getLogger(name)
