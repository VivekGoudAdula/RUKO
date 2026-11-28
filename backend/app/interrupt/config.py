"""RUKO Interrupt — Configurable cooldowns, priorities, and asset paths."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
WARNINGS_RESOURCE_PATH = Path(__file__).resolve().parent / "resources" / "warnings.json"
FRONTEND_WARNING_AUDIO_DIR = REPO_ROOT / "frontend" / "public" / "audio" / "warnings"

# Initial engineering defaults (not validated behavioural thresholds).
ELEVATED_COOLDOWN_SECONDS = 30.0
HIGH_PERSISTENT_REPEAT_SECONDS = 15.0
UNCERTAIN_COOLDOWN_SECONDS = 60.0
MAX_AUTO_WARNINGS_PER_SESSION = 8

SUPPORTED_WARNING_LOCALES: tuple[str, ...] = ("en-IN", "hi-IN", "te-IN", "ta-IN", "bn-IN")
