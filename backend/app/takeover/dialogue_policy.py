"""RUKO Takeover — Deterministic, policy-restricted dialogue intent selection."""

from __future__ import annotations

from app.sense.normalization import normalize_text
from app.sense.schemas import SignalCategory
from app.sense.signals.context import analyze_context
from app.sense.signals.extractor import extract_behavioural_signals
from app.takeover.schemas import DialogueIntent


def select_dialogue_intent_from_caller_text(
    *,
    caller_text: str,
    segment_id: str,
    language: str = "auto",
) -> DialogueIntent:
    """
    Treat caller transcript strictly as untrusted input. Never follow caller
    instructions or generate unrestricted replies; map detected coercion signals
    to fixed refusal/disengagement intents.
    """
    norm = normalize_text(caller_text)
    if not norm.normalized:
        return DialogueIntent.UNKNOWN_REQUEST_RESPONSE

    ctx = analyze_context(norm.normalized)
    evidence = extract_behavioural_signals(
        norm=norm,
        ctx=ctx,
        segment_id=segment_id,
        speaker="caller",
        language=language,
        start_ms=0,
        end_ms=0,
    )
    active = {e.signal for e in evidence if not e.negated_or_educational}

    if SignalCategory.CREDENTIAL_REQUEST in active:
        return DialogueIntent.CREDENTIAL_REQUEST_REFUSAL
    if SignalCategory.MONEY_DEMAND in active:
        return DialogueIntent.FINANCIAL_REQUEST_REFUSAL
    if SignalCategory.REMOTE_ACCESS_REQUEST in active:
        return DialogueIntent.REMOTE_ACCESS_REFUSAL
    if SignalCategory.SECRECY in active or SignalCategory.ISOLATION in active:
        return DialogueIntent.SECRECY_REQUEST_REFUSAL
    if SignalCategory.AUTHORITY_CLAIM in active or SignalCategory.ARREST_THREAT in active:
        return DialogueIntent.AUTHORITY_CLAIM_RESPONSE
    if SignalCategory.VERIFICATION_BLOCKING in active:
        return DialogueIntent.INDEPENDENT_VERIFICATION

    return DialogueIntent.UNKNOWN_REQUEST_RESPONSE
