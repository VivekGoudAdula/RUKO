"""RUKO Takeover — Configurable duration, response limits, and audio asset paths."""

from __future__ import annotations

from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = Path(__file__).resolve().parents[3]
RESPONSES_RESOURCE_PATH = Path(__file__).resolve().parent / "resources" / "responses.json"
_DEV_TAKEOVER_AUDIO_DIR = REPO_ROOT / "frontend" / "public" / "audio" / "takeover"
_STATIC_TAKEOVER_AUDIO_DIR = _BACKEND_ROOT / "static" / "dist" / "audio" / "takeover"
FRONTEND_TAKEOVER_AUDIO_DIR = (
    _DEV_TAKEOVER_AUDIO_DIR if _DEV_TAKEOVER_AUDIO_DIR.is_dir() else _STATIC_TAKEOVER_AUDIO_DIR
)

MAX_TAKEOVER_DURATION_SECONDS = 30
MAX_CONTEXTUAL_RESPONSES = 2
NO_SPEECH_DISENGAGE_SECONDS = 12.0
SUPPORTED_TAKEOVER_LOCALES: tuple[str, ...] = ("en-IN", "hi-IN", "te-IN", "ta-IN", "bn-IN")
