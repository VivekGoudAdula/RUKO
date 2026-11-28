"""RUKO Interrupt — Localized warning message library & bundled audio asset resolver."""

from __future__ import annotations

import json
from functools import lru_cache

from app.interrupt.config import (
    FRONTEND_WARNING_AUDIO_DIR,
    SUPPORTED_WARNING_LOCALES,
    WARNINGS_RESOURCE_PATH,
)
from app.interrupt.schemas import InterventionSeverity, WarningMessage


@lru_cache(maxsize=1)
def _load_library() -> dict:
    with WARNINGS_RESOURCE_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def normalize_warning_locale(locale: str | None) -> str:
    if locale and locale in SUPPORTED_WARNING_LOCALES:
        return locale
    if locale:
        prefix = locale.split("-")[0].lower()
        for supported in SUPPORTED_WARNING_LOCALES:
            if supported.lower().startswith(prefix):
                return supported
    return "en-IN"


def resolve_audio_url(message_id: str, locale: str) -> str | None:
    """Return local static audio URL only if a non-empty bundled file exists on disk."""
    candidate = FRONTEND_WARNING_AUDIO_DIR / locale / f"{message_id}.mp3"
    if candidate.exists() and candidate.stat().st_size > 128:
        return f"/audio/warnings/{locale}/{message_id}.mp3"
    return None


def get_warning_message(message_id: str, locale: str | None = None) -> WarningMessage:
    lib = _load_library()
    entry = lib.get(message_id) or lib["general_caution"]
    resolved_id = message_id if message_id in lib else "general_caution"
    norm_locale = normalize_warning_locale(locale)

    locales_map: dict[str, dict[str, str]] = entry["locales"]
    loc_data = locales_map.get(norm_locale) or locales_map["en-IN"]
    actual_locale = norm_locale if norm_locale in locales_map else "en-IN"

    return WarningMessage(
        message_id=resolved_id,
        category=entry["category"],
        severity=InterventionSeverity(entry["severity"]),
        locale=actual_locale,
        title=loc_data["title"],
        instruction=loc_data["instruction"],
        spoken_text=loc_data["spoken_text"],
        audio_url=resolve_audio_url(resolved_id, actual_locale),
    )


def list_warning_audio_coverage() -> dict[str, list[str]]:
    """Report which locales have bundled warning audio files present."""
    coverage: dict[str, list[str]] = {}
    for loc in SUPPORTED_WARNING_LOCALES:
        loc_dir = FRONTEND_WARNING_AUDIO_DIR / loc
        if loc_dir.exists():
            coverage[loc] = sorted(
                p.stem for p in loc_dir.glob("*.mp3") if p.is_file() and p.stat().st_size > 128
            )
        else:
            coverage[loc] = []
    return coverage
