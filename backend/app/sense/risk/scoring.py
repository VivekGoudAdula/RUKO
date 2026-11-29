"""RUKO Sense — Explainable deterministic risk fusion engine."""

from __future__ import annotations

import time
import uuid

from app.sense.config import (
    ENGINE_VERSION,
    SIGNAL_WEIGHTS,
    THRESHOLD_ELEVATED,
    THRESHOLD_HIGH,
)
from app.sense.risk.combinations import evaluate_combinations
from app.sense.risk.explanations import build_explanation
from app.sense.schemas import (
    ClassifierSupport,
    RiskAssessment,
    RiskLevel,
    SemanticSupport,
    SignalCategory,
    SignalEvidence,
)


def fuse_risk_assessment(
    *,
    protection_session_id: str,
    call_id: str | None,
    speaker: str,
    quality: str,
    preferred_warning_language: str,
    decayed_signals: dict[str, float],
    recent_evidence: list[SignalEvidence],
    context_codes: tuple[str, ...],
    classifier_support: ClassifierSupport,
    semantic_support: SemanticSupport,
    processing_latency_ms: int,
) -> RiskAssessment:
    """
    Combine behavioural signals, combinations, contextual safeguards,
    classifier support, optional semantic support, speaker attribution,
    and recognition quality into a bounded 0-100 heuristic RiskAssessment.
    """
    raw_score = 0.0
    for sig_name, weight_factor in decayed_signals.items():
        raw_score += SIGNAL_WEIGHTS.get(sig_name, 15) * weight_factor

    combo_bonus, suspected_category, combo_codes = evaluate_combinations(decayed_signals)
    raw_score += combo_bonus

    # Classifier acts strictly as bounded supporting evidence (max +/- 12 points),
    # never overriding strong behavioural evidence on its own.
    if classifier_support.available:
        if classifier_support.predicted_label == "suspected_scam":
            raw_score += round(12.0 * classifier_support.scam_score, 1)
        elif (
            classifier_support.predicted_label == "genuine"
            and not combo_codes
            and len(decayed_signals) <= 1
        ):
            raw_score -= round(10.0 * classifier_support.genuine_score, 1)

    # Optional ONNX semantic similarity provides small bounded support (+/- 8 points).
    if semantic_support.available:
        if (
            semantic_support.top_risk_similarity >= 0.72
            and semantic_support.top_risk_similarity > semantic_support.top_benign_similarity
        ):
            raw_score += 8.0
        elif semantic_support.top_benign_similarity >= 0.75 and not combo_codes:
            raw_score -= 6.0

    # Immediate caution for an active high-severity credential or remote-access request.
    if (
        decayed_signals.get("credential_request", 0.0) >= 0.75
        or decayed_signals.get("remote_access_request", 0.0) >= 0.75
    ) and raw_score < THRESHOLD_ELEVATED:
        raw_score = float(THRESHOLD_ELEVATED)

    # Single generic authority claim alone must not trigger high risk.
    if list(decayed_signals.keys()) == ["authority_claim"] and raw_score >= THRESHOLD_ELEVATED:
        raw_score = float(THRESHOLD_ELEVATED - 5)

    # Contextual dampening only when there is no strong multi-signal coercion elsewhere.
    if context_codes and not combo_codes and len(decayed_signals) == 0:
        raw_score = min(raw_score, 15.0)

    bounded_score = max(0, min(100, int(round(raw_score))))

    analysis_quality: str = "usable"
    if quality != "usable":
        analysis_quality = "limited"
    elif not semantic_support.available or not classifier_support.available:
        analysis_quality = "degraded"

    if bounded_score >= THRESHOLD_HIGH:
        risk_level = RiskLevel.HIGH
    elif bounded_score >= THRESHOLD_ELEVATED:
        risk_level = RiskLevel.ELEVATED
    elif (quality == "insufficient" and not decayed_signals) or (
        classifier_support.available
        and classifier_support.predicted_label == "ambiguous"
        and not decayed_signals
        and not context_codes
    ):
        risk_level = RiskLevel.UNCERTAIN
    else:
        risk_level = RiskLevel.LOW

    speaker_attr = speaker if speaker in ("caller", "elder", "mixed") else "unknown"
    explanation_codes: list[str] = [f"risk_{risk_level.value}"]
    explanation_codes.extend(f"signal_{s}" for s in sorted(decayed_signals.keys()))
    explanation_codes.extend(combo_codes)
    explanation_codes.extend(context_codes)
    if speaker_attr == "mixed":
        explanation_codes.append("speaker_uncertain_ambient")
    if analysis_quality != "usable":
        explanation_codes.append(f"quality_{analysis_quality}")

    explanation_text, recommended_action = build_explanation(
        risk_level=risk_level,
        speaker_attribution=speaker_attr,
        codes=explanation_codes,
        analysis_quality=analysis_quality,
    )

    sorted_signals = [SignalCategory(s) for s in sorted(decayed_signals.keys())]
    dedup_key = (
        f"{risk_level.value}:{'|'.join(s.value for s in sorted_signals)}:{suspected_category}"
    )

    return RiskAssessment(
        assessment_id=str(uuid.uuid4()),
        protection_session_id=protection_session_id,
        call_id=call_id,
        risk_score=bounded_score,
        risk_level=risk_level,
        suspected_category=suspected_category,
        signals=sorted_signals,
        evidence=recent_evidence[-8:],
        analysis_quality=analysis_quality,  # type: ignore[arg-type]
        speaker_attribution=speaker_attr,  # type: ignore[arg-type]
        recommended_action=recommended_action,
        explanation=explanation_text,
        explanation_codes=explanation_codes,
        identity_verified=False,
        engine_version=ENGINE_VERSION,
        processing_latency_ms=processing_latency_ms,
        classifier_support=classifier_support,
        semantic_support=semantic_support,
        dedup_key=dedup_key,
        preferred_warning_language=preferred_warning_language,
        created_at_ms=int(time.time() * 1000),
    )
