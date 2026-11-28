"""
RUKO Backend — Pytest configuration and isolated temporary SQLite fixtures.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_TEST_DIR = Path(tempfile.mkdtemp(prefix="ruko_pytest_"))
_TEST_DB_PATH = _TEST_DIR / "test_ruko.db"
_TEST_KEY_PATH = _TEST_DIR / ".test_installation.key"

os.environ["RUKO_MODE"] = "local"
os.environ["RUKO_PORT"] = "3000"
os.environ["RUKO_LOG_LEVEL"] = "WARNING"
os.environ["RUKO_LOG_FORMAT"] = "text"
os.environ["RUKO_ENABLE_API_DOCS"] = "true"
os.environ["RUKO_DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["RUKO_INSTALLATION_KEY_PATH"] = str(_TEST_KEY_PATH)
# Documented reduced-cost Argon2id settings for fast isolated test execution.
os.environ["RUKO_ARGON2_TIME_COST"] = "1"
os.environ["RUKO_ARGON2_MEMORY_COST"] = "1024"
os.environ["RUKO_ARGON2_PARALLELISM"] = "1"

for _key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "SARVAM_API_KEY", "BHASHINI_API_KEY"):
    os.environ.pop(_key, None)


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, None, None]:
    """Session-scoped FastAPI TestClient running with isolated SQLite + migrations."""
    from app.main import app

    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    """Ensure rate-limiter buckets do not leak across unrelated test cases."""
    from app.security.rate_limiting import rate_limiter

    rate_limiter.clear()
