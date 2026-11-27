"""
RUKO Backend — Centralized settings using Pydantic Settings.

All runtime configuration is sourced from environment variables.
The application must start without a .env file; every field has a safe default.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class RuntimeMode(str, Enum):
    """Supported application runtime modes."""

    local = "local"
    staging = "staging"
    production = "production"


class LogLevel(str, Enum):
    """Supported log levels."""

    debug = "DEBUG"
    info = "INFO"
    warning = "WARNING"
    error = "ERROR"
    critical = "CRITICAL"


class LogFormat(str, Enum):
    """Structured output format for logs."""

    json = "json"
    text = "text"


class Settings(BaseSettings):
    """
    RUKO application settings.

    Every field must have a default value so the application
    can start without any environment configuration.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # Do NOT raise an error when .env is missing.
        env_ignore_empty=True,
        # Silence the warning about missing .env file.
        extra="ignore",
        case_sensitive=False,
    )

    # --- Core -------------------------------------------------------
    ruko_mode: RuntimeMode = RuntimeMode.local
    ruko_host: str = "0.0.0.0"
    ruko_port: Annotated[int, Field(ge=1, le=65535)] = 3000
    ruko_log_level: LogLevel = LogLevel.info
    ruko_log_format: LogFormat = LogFormat.json
    ruko_request_timeout_seconds: Annotated[int, Field(gt=0)] = 10
    ruko_enable_api_docs: bool = True

    # --- CORS (narrowly scoped for local dev) -----------------------
    ruko_allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    # --- Future: speech model (Module 04) ---------------------------
    # These fields are stored but not used in Module 00.
    ruko_stt_model: str = "base"
    ruko_stt_device: str = "cpu"
    ruko_stt_compute_type: str = "int8"

    # --- Future: optional AI providers (Modules 05 / 08) -----------
    # Stored as plain str so Settings can be loaded without secrets.
    # Using Optional[SecretStr] is intentional for future hardening.
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    sarvam_api_key: str | None = None
    bhashini_api_key: str | None = None

    # --- Future: communication providers (Modules 03 / 07) ---------
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    firebase_project_id: str | None = None

    # --- Future: WebRTC (Module 03) ---------------------------------
    turn_server_url: str | None = None
    turn_username: str | None = None
    turn_credential: str | None = None

    @field_validator("ruko_port", mode="before")
    @classmethod
    def validate_port(cls, value: object) -> int:
        """Coerce string ports from environment and validate range."""
        try:
            port = int(str(value))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"RUKO_PORT must be an integer, got: {value!r}") from exc
        if not (1 <= port <= 65535):
            raise ValueError(f"RUKO_PORT must be between 1 and 65535, got: {port}")
        return port

    @field_validator("ruko_request_timeout_seconds", mode="before")
    @classmethod
    def validate_timeout(cls, value: object) -> int:
        """Coerce string timeouts and require a positive value."""
        try:
            timeout = int(str(value))
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"RUKO_REQUEST_TIMEOUT_SECONDS must be an integer, got: {value!r}"
            ) from exc
        if timeout <= 0:
            raise ValueError(f"RUKO_REQUEST_TIMEOUT_SECONDS must be positive, got: {timeout}")
        return timeout

    @property
    def is_production(self) -> bool:
        """True when running in production mode."""
        return self.ruko_mode == RuntimeMode.production

    @property
    def cors_origins(self) -> list[str]:
        """Return allowed CORS origins based on mode."""
        if self.is_production:
            # Restrict to same-origin in production.
            return []
        return self.ruko_allowed_origins


def get_settings() -> Settings:
    """
    Load and return application settings.

    Uses environment variables and optional .env file.
    Missing .env is not an error.
    """
    return Settings()


# Module-level singleton — constructed once at import time.
# Tests may override this via monkeypatching or env injection.
settings = get_settings()
