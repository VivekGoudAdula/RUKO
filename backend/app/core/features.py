"""
RUKO Backend — Centralized Phase 2 / Phase 3 feature gating.

Phase 2 (default, RUKO_PRODUCT_PHASE=2) exposes RUKO Core:
  Listen. Understand. Warn. Report.

Phase 3 (RUKO_PRODUCT_PHASE=3) unlocks RUKO Advanced:
  Connect. Intervene. Disengage.
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass

from app.core.config import settings
from app.core.exceptions import PhaseFeatureDisabledError

PRODUCT_PHASE_CORE = 2
PRODUCT_PHASE_ADVANCED = 3


@dataclass(frozen=True)
class FeatureFlags:
    """Resolved feature availability for the active product phase."""

    product_phase: int
    phase3_enabled: bool

    # Phase 2 — Active release
    incoming_call_screening: bool
    protected_webrtc_calling: bool
    speakerphone_monitoring: bool
    multilingual_speech_recognition: bool
    coercion_detection: bool
    spoken_safety_warnings: bool
    incident_reporting: bool
    evaluation_lab: bool

    # Phase 3 — Future release
    guardian_experience: bool
    guardian_pairing: bool
    guardian_dashboard: bool
    automatic_family_alerts: bool
    guardian_safety_checks: bool
    ai_caller_takeover: bool
    outgoing_voice_replacement: bool

    def to_dict(self) -> dict[str, bool | int]:
        """Serialize feature flags as a JSON-friendly dictionary."""
        return asdict(self)


def get_product_phase() -> int:
    """Return the active product phase (2 or 3), defaulting to Phase 2."""
    env_override = os.environ.get("RUKO_PRODUCT_PHASE")
    if env_override is not None and env_override.strip() != "":
        try:
            parsed = int(env_override.strip())
            if parsed in (PRODUCT_PHASE_CORE, PRODUCT_PHASE_ADVANCED):
                return parsed
        except ValueError:
            pass
    return settings.ruko_product_phase


def is_phase3_enabled() -> bool:
    """Return True only when RUKO_PRODUCT_PHASE is set to 3."""
    return get_product_phase() >= PRODUCT_PHASE_ADVANCED


def get_feature_flags() -> FeatureFlags:
    """Resolve all Phase 2 and Phase 3 feature flags for the current product phase."""
    phase = get_product_phase()
    phase3 = phase >= PRODUCT_PHASE_ADVANCED
    return FeatureFlags(
        product_phase=phase,
        phase3_enabled=phase3,
        incoming_call_screening=True,
        protected_webrtc_calling=True,
        speakerphone_monitoring=True,
        multilingual_speech_recognition=True,
        coercion_detection=True,
        spoken_safety_warnings=True,
        incident_reporting=True,
        evaluation_lab=True,
        guardian_experience=phase3,
        guardian_pairing=phase3,
        guardian_dashboard=phase3,
        automatic_family_alerts=phase3,
        guardian_safety_checks=phase3,
        ai_caller_takeover=phase3,
        outgoing_voice_replacement=phase3,
    )


def require_phase3_feature(feature_name: str) -> None:
    """FastAPI dependency / guard that blocks access when Phase 3 is disabled."""
    if not is_phase3_enabled():
        raise PhaseFeatureDisabledError(
            feature_name=feature_name, required_phase=PRODUCT_PHASE_ADVANCED
        )


def phase3_dependency(feature_name: str):
    """Create a FastAPI dependency callable for gating a Phase 3 router or endpoint."""

    def _guard() -> None:
        require_phase3_feature(feature_name)

    return _guard
