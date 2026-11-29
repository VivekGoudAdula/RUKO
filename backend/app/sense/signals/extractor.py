"""RUKO Sense — Multilingual behavioural signal extraction with exact transcript anchoring."""

from __future__ import annotations

import re

from app.sense.normalization import NormalizedText
from app.sense.schemas import SignalCategory, SignalEvidence, SignalStrength
from app.sense.signals.context import ContextAssessment, load_pattern_resources


def _find_original_slice(original: str, phrase: str) -> str:
    """
    Locate the matching span in the original transcript (case-insensitive for Latin),
    never inventing phrases that do not appear in the transcript.
    """
    idx = original.lower().find(phrase.lower())
    if idx != -1:
        return original[idx : idx + len(phrase)]
    # Fallback: match tokens flexibly across punctuation/spacing inside original text.
    parts = [re.escape(p) for p in phrase.split() if p]
    if parts:
        m = re.search(r"[\s,.:;!?-]+".join(parts), original, flags=re.IGNORECASE)
        if m:
            return m.group(0)
    return original[:120]


def _pattern_matches(normalized: str, phrase: str) -> bool:
    if len(phrase) <= 4 and phrase.isascii():
        return bool(re.search(rf"\b{re.escape(phrase)}\b", normalized))
    return phrase in normalized


def extract_behavioural_signals(
    *,
    norm: NormalizedText,
    ctx: ContextAssessment,
    segment_id: str,
    speaker: str,
    language: str,
    start_ms: int,
    end_ms: int,
) -> list[SignalEvidence]:
    """
    Extract deduplicated behavioural signals from normalized text while anchoring
    every evidence item to the actual original transcript text.
    """
    if not norm.normalized:
        return []

    resources = load_pattern_resources()
    signal_defs: dict[str, dict[str, list[str]]] = resources.get("signals", {})
    evidence: list[SignalEvidence] = []
    seen_signals: set[str] = set()

    # Safety advice ("never share your OTP") or educational/quoted scam stories
    # ("police warn people about scammers who threaten digital arrest") soften rules.
    softened = ctx.is_safety_advice or ctx.is_educational_or_quoted

    for sig_name, tiers in signal_defs.items():
        if sig_name in seen_signals:
            continue

        matched_phrase: str | None = None
        strength = SignalStrength.MODERATE

        for phrase in tiers.get("strong", []):
            if _pattern_matches(norm.normalized, phrase):
                matched_phrase = phrase
                strength = SignalStrength.STRONG
                break

        if matched_phrase is None:
            for phrase in tiers.get("moderate", []):
                if _pattern_matches(norm.normalized, phrase):
                    matched_phrase = phrase
                    strength = SignalStrength.WEAK if softened else SignalStrength.MODERATE
                    break

        if matched_phrase is None:
            continue

        # Suppress false-positive credential_request when user gives safety advice like "never share OTP".
        negated_or_edu = softened
        if sig_name == "credential_request" and (
            ctx.is_safety_advice or ctx.has_negation_near_credential
        ):
            negated_or_edu = True
            strength = SignalStrength.WEAK

        # If verification is actively encouraged ("call your daughter and ask her"),
        # do not treat "call your daughter" as isolation.
        if sig_name in ("isolation", "verification_blocking") and ctx.encourages_verification:
            negated_or_edu = True
            strength = SignalStrength.WEAK

        seen_signals.add(sig_name)
        evidence.append(
            SignalEvidence(
                signal=SignalCategory(sig_name),
                matched_text=_find_original_slice(norm.original, matched_phrase),
                segment_id=segment_id,
                speaker=speaker,
                language=language or "unknown",
                start_ms=start_ms,
                end_ms=end_ms,
                strength=strength,
                method="contextual_rule",
                negated_or_educational=negated_or_edu,
            )
        )

    return evidence
