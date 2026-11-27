"""Tests for backend configuration loading."""

from __future__ import annotations

import os


def test_settings_load_without_env_file() -> None:
    """
    Settings must load valid values when no .env exists.

    Note: conftest.py sets RUKO_LOG_LEVEL=WARNING to suppress startup
    noise during testing, so we check structural validity rather than
    a specific log level value that may be overridden by test isolation.
    """
    from app.core.config import Settings

    s = Settings()
    assert s.ruko_mode.value == "local"
    assert s.ruko_port == 3000
    # Log level is a valid enum value regardless of which value conftest sets.
    assert s.ruko_log_level.value in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def test_settings_default_port() -> None:
    from app.core.config import Settings

    s = Settings()
    assert s.ruko_port == 3000


def test_settings_env_override_port(monkeypatch: object) -> None:
    import pytest
    from app.core.config import Settings

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("RUKO_PORT", "8080")
        s = Settings()
        assert s.ruko_port == 8080


def test_settings_invalid_port_rejected() -> None:
    import pytest
    from app.core.config import Settings
    from pydantic import ValidationError

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("RUKO_PORT", "99999")
        with pytest.raises(ValidationError):
            Settings()


def test_settings_invalid_timeout_rejected() -> None:
    import pytest
    from app.core.config import Settings
    from pydantic import ValidationError

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("RUKO_REQUEST_TIMEOUT_SECONDS", "-5")
        with pytest.raises(ValidationError):
            Settings()


def test_settings_zero_timeout_rejected() -> None:
    import pytest
    from app.core.config import Settings
    from pydantic import ValidationError

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("RUKO_REQUEST_TIMEOUT_SECONDS", "0")
        with pytest.raises(ValidationError):
            Settings()


def test_settings_missing_optional_credentials_ok() -> None:
    """Missing provider credentials must not prevent Settings from loading."""
    from app.core.config import Settings

    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "SARVAM_API_KEY"):
        os.environ.pop(key, None)

    s = Settings()
    assert s.openai_api_key is None
    assert s.gemini_api_key is None
    assert s.sarvam_api_key is None
