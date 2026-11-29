"""
RUKO Backend — Capability registry service.

Maintains the authoritative list of RUKO capabilities with their
current implementation status.
"""

from __future__ import annotations

from app import VERSION
from app.core.config import settings
from app.core.features import get_feature_flags, get_product_phase, is_phase3_enabled
from app.schemas.system import CapabilitiesResponse, CapabilityInfo, CapabilityStatus

_CAPABILITY_REGISTRY: list[CapabilityInfo] = [
    CapabilityInfo(
        id="backend_api",
        name="Backend API",
        status=CapabilityStatus.available,
        required=True,
        reason=None,
    ),
    CapabilityInfo(
        id="persistent_storage",
        name="SQLite persistent storage & migrations",
        status=CapabilityStatus.available,
        required=True,
        reason=None,
    ),
    CapabilityInfo(
        id="identity_management",
        name="Elder and guardian identity management",
        status=CapabilityStatus.available,
        required=True,
        reason=None,
    ),
    CapabilityInfo(
        id="authentication",
        name="Session authentication & CSRF protection",
        status=CapabilityStatus.available,
        required=True,
        reason=None,
    ),
    CapabilityInfo(
        id="guardian_pairing",
        name="Two-stage guardian pairing & permissions",
        status=CapabilityStatus.available,
        required=False,
        reason=None,
    ),
    CapabilityInfo(
        id="trusted_contacts",
        name="Trusted-contact registry",
        status=CapabilityStatus.available,
        required=False,
        reason=None,
    ),
    CapabilityInfo(
        id="consent_management",
        name="Privacy & monitoring consent management",
        status=CapabilityStatus.available,
        required=True,
        reason=None,
    ),
    CapabilityInfo(
        id="protection_sessions",
        name="Protection session boundaries",
        status=CapabilityStatus.available,
        required=False,
        reason=None,
    ),
    # --- Future Modules (03–10) — strictly not_implemented -------------
    CapabilityInfo(
        id="voice_calling",
        name="WebRTC voice calling",
        status=CapabilityStatus.available,
        required=False,
        reason=None,
    ),
    CapabilityInfo(
        id="call_screening",
        name="Incoming call screening",
        status=CapabilityStatus.available,
        required=False,
        reason=None,
    ),
    CapabilityInfo(
        id="speech_to_text",
        name="Multilingual speech recognition",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 04 — Ruko Voice. Requires Faster-Whisper.",
    ),
    CapabilityInfo(
        id="voice_activity_detection",
        name="Voice activity detection",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 04 — Ruko Voice. Requires Silero VAD.",
    ),
    CapabilityInfo(
        id="coercion_detection",
        name="Psychological coercion detection",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 05 — Ruko Sense.",
    ),
    CapabilityInfo(
        id="spoken_intervention",
        name="Spoken voice intervention",
        status=CapabilityStatus.available,
        required=False,
        reason=None,
    ),
    CapabilityInfo(
        id="guardian_alerts",
        name="Real-time guardian alerts",
        status=CapabilityStatus.available,
        required=False,
        reason="Connected web-session notifications active (no SMS/push).",
    ),
    CapabilityInfo(
        id="ai_call_takeover",
        name="Authorized AI call handling",
        status=CapabilityStatus.available,
        required=False,
        reason="Controlled WebRTC calls only; native cellular calls not supported.",
    ),
    CapabilityInfo(
        id="incident_reporting",
        name="Cybercrime incident reporting",
        status=CapabilityStatus.available,
        required=False,
        reason="Prepares user-reviewed drafts and PDF exports; does not submit official complaints.",
    ),
    CapabilityInfo(
        id="evaluation_lab",
        name="Reproducible evaluation laboratory",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 10 — Ruko Evaluation Lab.",
    ),
]


def get_capabilities_response() -> CapabilitiesResponse:
    """Build and return the current capability response with live voice readiness."""
    from app.voice.model_manager import model_manager

    readiness = model_manager.readiness()
    resolved: list[CapabilityInfo] = []
    for cap in _CAPABILITY_REGISTRY:
        if cap.id == "speech_to_text":
            if readiness.status == "ready":
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.available,
                        required=False,
                        reason=None,
                    )
                )
            elif readiness.status == "initializing":
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.initializing,
                        required=False,
                        reason=f"Loading Faster-Whisper ({readiness.model}).",
                    )
                )
            else:
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.unavailable,
                        required=False,
                        reason=readiness.error or "Speech model not loaded.",
                    )
                )
        elif cap.id == "voice_activity_detection":
            if readiness.vad_available:
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.available,
                        required=False,
                        reason=None,
                    )
                )
            elif readiness.status == "initializing":
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.initializing,
                        required=False,
                        reason="Initializing Silero VAD.",
                    )
                )
            else:
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.degraded,
                        required=False,
                        reason="Silero VAD unavailable; fixed-window fallback active.",
                    )
                )
        elif cap.id == "coercion_detection":
            from app.sense.engine import sense_engine

            sense_status = sense_engine.status()
            cap_status = (
                CapabilityStatus.available
                if sense_status.status == "available"
                else CapabilityStatus.degraded
            )
            resolved.append(
                CapabilityInfo(
                    id=cap.id,
                    name=cap.name,
                    status=cap_status,
                    required=False,
                    reason=sense_status.semantic_reason,
                )
            )
        elif cap.id == "evaluation_lab":
            from pathlib import Path

            metrics_file = next(
                (
                    p / "evaluation" / "results" / "transcript_metrics.json"
                    for p in Path(__file__).resolve().parents
                    if (p / "evaluation" / "results" / "transcript_metrics.json").is_file()
                ),
                Path(__file__).resolve().parents[2]
                / "evaluation"
                / "results"
                / "transcript_metrics.json",
            )
            if metrics_file.is_file():
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.available,
                        required=False,
                        reason=None,
                    )
                )
            else:
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.unavailable,
                        required=False,
                        reason="Evaluation not yet run.",
                    )
                )
        elif cap.id in ("guardian_pairing", "guardian_alerts", "ai_call_takeover"):
            if is_phase3_enabled():
                resolved.append(cap)
            else:
                resolved.append(
                    CapabilityInfo(
                        id=cap.id,
                        name=cap.name,
                        status=CapabilityStatus.disabled,
                        required=False,
                        reason="Implemented for Round 3; disabled in Round 2 (RUKO_PRODUCT_PHASE=2).",
                    )
                )
        else:
            resolved.append(cap)

    flags = get_feature_flags()
    return CapabilitiesResponse(
        version=VERSION,
        mode=settings.ruko_mode.value,
        product_phase=get_product_phase(),
        features=flags.to_dict(),
        capabilities=resolved,
    )
