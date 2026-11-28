"""RUKO Sense — Multilingual text normalization preserving native scripts & negations."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_ABBREVIATION_MAP: dict[str, str] = {
    "o.t.p": "otp",
    "o t p": "otp",
    "one time password": "otp",
    "u.p.i": "upi",
    "u p i": "upi",
    "c.b.i": "cbi",
    "r.b.i": "rbi",
    "k.y.c": "kyc",
    "e.d": "ed",
    "f.i.r": "fir",
    "a.t.m": "atm",
    "adhar": "aadhaar",
    "aadhar": "aadhaar",
    "any desk": "anydesk",
    "team viewer": "teamviewer",
    "quick support": "quicksupport",
    "digital arrest": "digital arrest",
    "rs.": "rupees ",
    "inr": "rupees",
    "₹": "rupees ",
}

_CURRENCY_RE = re.compile(r"(?:₹|rs\.?|inr)\s*([0-9][0-9,]*)", re.IGNORECASE)
_WHITESPACE_RE = re.compile(r"\s+")
# Preserve word characters across Unicode scripts (Devanagari, Telugu, Tamil, Bengali, Latin)
# and spaces/digits; strip stray punctuation that fragments tokens.
_PUNCT_STRIP_RE = re.compile(r"[^\w\s\u0900-\u097F\u0980-\u09FF\u0B80-\u0BFF\u0C00-\u0C7F]+")


@dataclass(frozen=True)
class NormalizedText:
    original: str
    normalized: str
    tokens: tuple[str, ...]
    detected_scripts: tuple[str, ...]
    has_currency_or_amount: bool


def _detect_scripts(text: str) -> tuple[str, ...]:
    scripts: list[str] = []
    if re.search(r"[\u0900-\u097F]", text):
        scripts.append("hi")
    if re.search(r"[\u0C00-\u0C7F]", text):
        scripts.append("te")
    if re.search(r"[\u0B80-\u0BFF]", text):
        scripts.append("ta")
    if re.search(r"[\u0980-\u09FF]", text):
        scripts.append("bn")
    if re.search(r"[A-Za-z]", text):
        scripts.append("en")
    return tuple(scripts) if scripts else ("unknown",)


def normalize_text(raw_text: str) -> NormalizedText:
    """
    Normalize multilingual transcripts while preserving:
    - Original transcript text verbatim.
    - Native scripts (Devanagari, Telugu, Tamil, Bengali).
    - Negation words in all supported languages (never stripped).
    - Meaningful numbers, currency amounts, and banking/authority abbreviations.
    """
    original = raw_text.strip()
    if not original:
        return NormalizedText(
            original="",
            normalized="",
            tokens=(),
            detected_scripts=("unknown",),
            has_currency_or_amount=False,
        )

    nfkc = unicodedata.normalize("NFKC", original)
    lowered = nfkc.lower()
    has_currency = bool(_CURRENCY_RE.search(lowered))

    # Normalize spaced/dotted abbreviations before stripping punctuation.
    for src, dst in _ABBREVIATION_MAP.items():
        if src in lowered:
            lowered = lowered.replace(src, dst)

    lowered = _CURRENCY_RE.sub(r"rupees \1", lowered)
    cleaned = _PUNCT_STRIP_RE.sub(" ", lowered)
    normalized = _WHITESPACE_RE.sub(" ", cleaned).strip()
    tokens = tuple(tok for tok in normalized.split(" ") if tok)

    return NormalizedText(
        original=original,
        normalized=normalized,
        tokens=tokens,
        detected_scripts=_detect_scripts(nfkc),
        has_currency_or_amount=has_currency,
    )
