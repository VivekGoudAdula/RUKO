"""
RUKO Backend — Pytest configuration and shared fixtures.

All tests must run without:
  - Internet access
  - Secret keys
  - External databases
  - AI model downloads
  - Paid services
"""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

# Isolate tests from any real .env file or environment secrets.
# These must be set before the app module is imported.
os.environ.setdefault("RUKO_MODE", "local")
os.environ.setdefault("RUKO_PORT", "3000")
os.environ.setdefault("RUKO_LOG_LEVEL", "WARNING")  # Suppress startup noise in tests
os.environ.setdefault("RUKO_LOG_FORMAT", "text")
os.environ.setdefault("RUKO_ENABLE_API_DOCS", "true")

# Ensure no AI provider keys leak from the host environment.
for _key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "SARVAM_API_KEY", "BHASHINI_API_KEY"):
    os.environ.pop(_key, None)


@pytest.fixture(scope="session")
def client() -> TestClient:
    """
    Session-scoped FastAPI TestClient.

    Uses the lifespan context manager to simulate startup/shutdown.
    """
    from app.main import app

    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
