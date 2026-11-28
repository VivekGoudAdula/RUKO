"""
RUKO Backend — Capability registry service.

Maintains the authoritative list of RUKO capabilities with their
current implementation status.
"""

from __future__ import annotations

from app import VERSION
from app.core.config import settings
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
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 06 — Ruko Interrupt.",
    ),
    CapabilityInfo(
        id="guardian_alerts",
        name="Real-time guardian alerts",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 07 — Ruko Guardian.",
    ),
    CapabilityInfo(
        id="ai_call_takeover",
        name="Authorized AI call handling",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 08 — Ruko Takeover.",
    ),
    CapabilityInfo(
        id="incident_reporting",
        name="Cybercrime incident reporting",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 09 — Ruko Rescue.",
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
    """Build and return the current capability response."""
    return CapabilitiesResponse(
        version=VERSION,
        mode=settings.ruko_mode.value,
        capabilities=_CAPABILITY_REGISTRY,
    )
