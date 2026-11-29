"""
RUKO Backend — Centralized settings using Pydantic Settings.

All runtime configuration is sourced from environment variables.
The application must start without a .env file; every field has a safe default.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import Field, field_validator, model_validator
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

    Every field has a default value so the application can start without
    any .env file or external provider credentials.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    # --- Core (Module 00) -------------------------------------------
    ruko_mode: RuntimeMode = RuntimeMode.local
    ruko_product_phase: int = 2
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

    # --- Database & Security (Module 02) ----------------------------
    # Local default stores SQLite under ./data/ruko.db; Docker overrides to /data/ruko.db.
    ruko_database_url: str = "sqlite:///./data/ruko.db"
    ruko_database_busy_timeout_ms: Annotated[int, Field(ge=100)] = 5000
    ruko_installation_key_path: str | None = None

    # Authentication sessions & cookies
    ruko_auth_session_ttl_hours: Annotated[int, Field(ge=1)] = 168  # 7 days
    ruko_auth_idle_timeout_hours: Annotated[int, Field(ge=1)] = 24
    ruko_last_seen_update_interval_seconds: Annotated[int, Field(ge=0)] = 300
    ruko_cookie_secure: bool = False
    ruko_session_cookie_name: str = "ruko_session"

    # Argon2id password hashing parameters
    ruko_argon2_time_cost: Annotated[int, Field(ge=1)] = 2
    ruko_argon2_memory_cost: Annotated[int, Field(ge=1024)] = 65536
    ruko_argon2_parallelism: Annotated[int, Field(ge=1)] = 1

    # Guardian pairing
    ruko_pairing_code_ttl_minutes: Annotated[int, Field(ge=1)] = 10
    ruko_pairing_request_ttl_hours: Annotated[int, Field(ge=1)] = 24
    ruko_max_pairing_attempts: Annotated[int, Field(ge=1)] = 5

    # --- Communication & WebRTC (Module 03) -------------------------
    ruko_stun_urls: list[str] = ["stun:stun.l.google.com:19302"]
    ruko_turn_url: str | None = None
    ruko_turn_username: str | None = None
    ruko_turn_credential: str | None = None
    ruko_call_ring_timeout_seconds: Annotated[int, Field(ge=5, le=180)] = 45
    ruko_ws_max_message_bytes: Annotated[int, Field(ge=1024, le=262144)] = 65536

    # --- Speech & Voice Processing (Module 04) ----------------------
    ruko_stt_model: str = "base"
    ruko_stt_device: str = "cpu"
    ruko_stt_compute_type: str = "int8"
    ruko_stt_cpu_threads: Annotated[int, Field(ge=1, le=32)] = 4
    ruko_stt_num_workers: Annotated[int, Field(ge=1, le=4)] = 1
    ruko_stt_download_root: str | None = None
    ruko_stt_eager_load: bool = True
    ruko_audio_sample_rate: Annotated[int, Field(ge=8000, le=48000)] = 16000
    ruko_audio_max_buffer_seconds: Annotated[int, Field(ge=5, le=60)] = 15
    ruko_transcript_window_seconds: Annotated[int, Field(ge=15, le=300)] = 60
    ruko_vad_threshold: float = 0.5
    ruko_vad_min_speech_ms: int = 250
    ruko_vad_min_silence_ms: int = 500
    ruko_vad_max_chunk_seconds: float = 5.0

    # --- Future: optional AI providers (Modules 05 / 08) -----------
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

    @field_validator("ruko_product_phase", mode="before")
    @classmethod
    def validate_product_phase(cls, value: object) -> int:
        """Coerce string product phase from environment and restrict to Phase 2 or 3."""
        try:
            phase = int(str(value))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"RUKO_PRODUCT_PHASE must be 2 or 3, got: {value!r}") from exc
        if phase not in (2, 3):
            raise ValueError(f"RUKO_PRODUCT_PHASE must be 2 or 3, got: {phase}")
        return phase

    @model_validator(mode="after")
    def validate_production_security(self) -> Settings:
        """Reject insecure cookie configuration in public production mode."""
        if self.ruko_mode == RuntimeMode.production and not self.ruko_cookie_secure:
            raise ValueError("RUKO_COOKIE_SECURE must be true when RUKO_MODE=production.")
        return self

    @property
    def is_production(self) -> bool:
        """True when running in production mode."""
        return self.ruko_mode == RuntimeMode.production

    @property
    def cors_origins(self) -> list[str]:
        """Return allowed CORS origins based on mode."""
        if self.is_production:
            return []
        return self.ruko_allowed_origins


def get_settings() -> Settings:
    """Load and return application settings."""
    return Settings()


settings = get_settings()
