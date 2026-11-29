"""RUKO Sense — Contextual false-positive analysis (negation, advice, education, verification)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache

from app.sense.config import SIGNALS_RESOURCES_DIR


@dataclass(frozen=True)
class ContextAssessment:
    is_safety_advice: bool
    is_educational_or_quoted: bool
    encourages_verification: bool
    has_negation_near_credential: bool
    context_codes: tuple[str, ...]


@lru_cache(maxsize=1)
def load_pattern_resources() -> dict:
    path = SIGNALS_RESOURCES_DIR / "patterns.json"
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def analyze_context(normalized_text: str) -> ContextAssessment:
    """
    Evaluate whether a transcript segment represents legitimate safety advice,
    fraud-awareness education, quoted scam descriptions, or verification encouragement.
    """
    resources = load_pattern_resources()
    cues = resources.get("context_cues", {})

    is_advice = any(phrase in normalized_text for phrase in cues.get("safety_advice", []))
    is_edu = any(phrase in normalized_text for phrase in cues.get("educational_or_quoted", []))
    encourages_verify = any(
        phrase in normalized_text for phrase in cues.get("verification_encouragement", [])
    )

    # Check if a negation precedes credential/money terms without coercive demand framing.
    neg_near_cred = False
    if any(
        tok in normalized_text
        for tok in ("otp", "pin", "password", "ओटीपी", "ఓటీపీ", "ஓடிபி", "ওটিপি")
    ):
        for neg in cues.get("negation_prefixes", []):
            idx_neg = normalized_text.find(neg)
            if idx_neg != -1:
                window = normalized_text[idx_neg : idx_neg + 48]
                if any(
                    w in window
                    for w in (
                        "share",
                        "give",
                        "tell",
                        "otp",
                        "pin",
                        "बताना",
                        "शेयर",
                        "చెప్ప",
                        "பகிர",
                        "শেয়ার",
                    )
                ):
                    neg_near_cred = True
                    break

    codes: list[str] = []
    if is_advice:
        codes.append("context_safety_advice")
    if is_edu:
        codes.append("context_educational_or_quoted")
    if encourages_verify:
        codes.append("context_verification_encouraged")
    if neg_near_cred and not is_advice:
        codes.append("context_negated_credential_mention")

    return ContextAssessment(
        is_safety_advice=is_advice,
        is_educational_or_quoted=is_edu,
        encourages_verification=encourages_verify,
        has_negation_near_credential=neg_near_cred,
        context_codes=tuple(codes),
    )
