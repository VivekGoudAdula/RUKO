"""RUKO Takeover — Localized predefined assistant responses & bundled audio resolver."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache

from app.takeover.config import (
    FRONTEND_TAKEOVER_AUDIO_DIR,
    RESPONSES_RESOURCE_PATH,
    SUPPORTED_TAKEOVER_LOCALES,
)
from app.takeover.schemas import DialogueIntent


@dataclass(frozen=True)
class TakeoverResponseAsset:
    intent: DialogueIntent
    locale: str
    spoken_text: str
    audio_url: str | None


@lru_cache(maxsize=1)
def _load_responses() -> dict[str, dict[str, str]]:
    with RESPONSES_RESOURCE_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def normalize_takeover_locale(locale: str | None) -> str:
    if locale and locale in SUPPORTED_TAKEOVER_LOCALES:
        return locale
    if locale:
        prefix = locale.split("-")[0].lower()
        for loc in SUPPORTED_TAKEOVER_LOCALES:
            if loc.lower().startswith(prefix):
                return loc
    return "en-IN"


def resolve_takeover_audio_url(intent: DialogueIntent, locale: str) -> str | None:
    for loc in (locale, "en-IN"):
        candidate = FRONTEND_TAKEOVER_AUDIO_DIR / loc / f"{intent.value}.mp3"
        if candidate.exists() and candidate.stat().st_size > 128:
            return f"/audio/takeover/{loc}/{intent.value}.mp3"
    return None


def get_takeover_response(
    intent: DialogueIntent, locale: str | None = None
) -> TakeoverResponseAsset:
    lib = _load_responses()
    norm_loc = normalize_takeover_locale(locale)
    intent_map = lib.get(intent.value) or lib[DialogueIntent.UNKNOWN_REQUEST_RESPONSE.value]
    actual_loc = norm_loc if norm_loc in intent_map else "en-IN"
    return TakeoverResponseAsset(
        intent=intent,
        locale=actual_loc,
        spoken_text=intent_map[actual_loc],
        audio_url=resolve_takeover_audio_url(intent, actual_loc),
    )


def list_takeover_audio_coverage() -> dict[str, list[str]]:
    coverage: dict[str, list[str]] = {}
    for loc in SUPPORTED_TAKEOVER_LOCALES:
        loc_dir = FRONTEND_TAKEOVER_AUDIO_DIR / loc
        if loc_dir.exists():
            coverage[loc] = sorted(
                p.stem for p in loc_dir.glob("*.mp3") if p.is_file() and p.stat().st_size > 128
            )
        else:
            coverage[loc] = []
    return coverage
