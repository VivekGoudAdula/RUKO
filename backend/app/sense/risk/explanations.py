"""RUKO Sense — Non-accusatory, localizable explanation builder."""

from __future__ import annotations

from app.sense.schemas import RiskLevel


def build_explanation(
    *,
    risk_level: RiskLevel,
    speaker_attribution: str,
    codes: list[str],
    analysis_quality: str,
) -> tuple[str, str]:
    """
    Build a plain-language, non-accusatory explanation and recommended action.
    Never claims 'Safe caller' or 'Definitely a scammer'.
    """
    if risk_level == RiskLevel.HIGH:
        action = "caution_and_independent_verification"
        base = (
            "This conversation contains multiple signs of possible financial or "
            "psychological manipulation. Do not share OTPs, PINs, or transfer money "
            "before verifying independently with family or your bank."
        )
    elif risk_level == RiskLevel.ELEVATED:
        action = "stay_cautious_and_verify"
        base = (
            "Some concerning pressure or sensitive requests were detected. "
            "Pause and verify independently before sharing details or taking action."
        )
    elif risk_level == RiskLevel.UNCERTAIN:
        action = "monitor_with_caution"
        base = (
            "Audio quality or context is currently insufficient for a reliable "
            "assessment. Continue exercising normal caution."
        )
    else:
        action = "continue_monitoring"
        base = "Low detected risk based on the speech analyzed so far."

    if speaker_attribution == "mixed" and risk_level in (RiskLevel.ELEVATED, RiskLevel.HIGH):
        base += " Speaker separation is unavailable on speakerphone audio."
    if analysis_quality in ("limited", "degraded"):
        base += " Analysis is operating with limited or fallback components."

    return base, action
