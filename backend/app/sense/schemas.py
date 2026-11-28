"""RUKO Sense — Typed schemas for behavioural evidence, risk assessments, and events."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class SignalCategory(str, Enum):
    AUTHORITY_CLAIM = "authority_claim"
    ARREST_THREAT = "arrest_threat"
    SECRECY = "secrecy"
    URGENCY = "urgency"
    MONEY_DEMAND = "money_demand"
    STAY_ON_LINE = "stay_on_line"
    ISOLATION = "isolation"
    CREDENTIAL_REQUEST = "credential_request"
    REMOTE_ACCESS_REQUEST = "remote_access_request"
    VERIFICATION_BLOCKING = "verification_blocking"
    EMOTIONAL_MANIPULATION = "emotional_manipulation"
    IMPERSONATION_CLAIM = "impersonation_claim"


class RiskLevel(str, Enum):
    LOW = "low"
    ELEVATED = "elevated"
    HIGH = "high"
    UNCERTAIN = "uncertain"
    UNAVAILABLE = "unavailable"


class SignalStrength(str, Enum):
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"


class SignalEvidence(BaseModel):
    """Structured evidence item anchored to an actual transcript segment."""

    signal: SignalCategory
    matched_text: str
    segment_id: str
    speaker: str
    language: str
    start_ms: int
    end_ms: int
    strength: SignalStrength = SignalStrength.MODERATE
    method: str = "contextual_rule"
    negated_or_educational: bool = False


class SemanticSupport(BaseModel):
    available: bool
    model_id: str
    top_risk_pattern: str | None = None
    top_risk_similarity: float = 0.0
    top_benign_pattern: str | None = None
    top_benign_similarity: float = 0.0


class ClassifierSupport(BaseModel):
    available: bool
    predicted_label: Literal["suspected_scam", "genuine", "ambiguous", "unavailable"] = (
        "unavailable"
    )
    scam_score: float = 0.0
    genuine_score: float = 0.0
    ambiguous_score: float = 0.0


class RiskAssessment(BaseModel):
    """Explainable heuristic coercion assessment for a protection session."""

    assessment_id: str
    protection_session_id: str
    call_id: str | None = None
    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    suspected_category: str
    signals: list[SignalCategory] = Field(default_factory=list)
    evidence: list[SignalEvidence] = Field(default_factory=list)
    analysis_quality: Literal["usable", "limited", "degraded", "insufficient"] = "usable"
    speaker_attribution: Literal["caller", "elder", "mixed", "unknown"] = "unknown"
    recommended_action: str
    explanation: str
    explanation_codes: list[str] = Field(default_factory=list)
    identity_verified: bool = False
    engine_version: str = "sense-v1"
    processing_latency_ms: int = 0
    classifier_support: ClassifierSupport | None = None
    semantic_support: SemanticSupport | None = None
    dedup_key: str = ""
    preferred_warning_language: str = "en-IN"
    created_at_ms: int = 0


class SenseStatusResponse(BaseModel):
    status: Literal["available", "initializing", "degraded", "unavailable"]
    engine_version: str
    classifier_loaded: bool
    semantic_available: bool
    semantic_reason: str | None = None
    active_sessions: int = 0


class AnalyzeTranscriptRequest(BaseModel):
    """Authenticated dev/evaluation transcript analysis payload (distinct from live WS)."""

    text: str = Field(min_length=1, max_length=2000)
    language: str = Field(default="auto", max_length=12)
    speaker: Literal["caller", "elder", "mixed"] = "caller"
    protection_session_id: str | None = Field(default=None, max_length=64)
