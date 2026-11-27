"""
RUKO Backend — Capability registry service.

Maintains the authoritative list of RUKO capabilities with their
current implementation status. Future modules should update this
registry when they implement new capabilities.

IMPORTANT: A capability must only be marked 'available' when it is
genuinely implemented and operational. The presence of an API key or
environment variable is never sufficient to mark a capability available.
"""

from __future__ import annotations

from app import VERSION
from app.core.config import settings
from app.schemas.system import CapabilitiesResponse, CapabilityInfo, CapabilityStatus

# ---------------------------------------------------------------------------
# Capability definitions
# ---------------------------------------------------------------------------
# Update status here when a module is implemented.
# 'required=True' means the core app cannot function without it.
# ---------------------------------------------------------------------------

_CAPABILITY_REGISTRY: list[CapabilityInfo] = [
    CapabilityInfo(
        id="backend_api",
        name="Backend API",
        status=CapabilityStatus.available,
        required=True,
        reason=None,
    ),
    CapabilityInfo(
        id="voice_calling",
        name="WebRTC voice calling",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 03 — Ruko Screen & Communication.",
    ),
    CapabilityInfo(
        id="call_screening",
        name="Incoming call screening",
        status=CapabilityStatus.not_implemented,
        required=False,
        reason="Planned for Module 03 — Ruko Screen & Communication.",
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
    """
    Build and return the current capability response.

    The registry is statically defined for Module 00.
    Future modules may inject dynamic availability checks.
    """
    return CapabilitiesResponse(
        version=VERSION,
        mode=settings.ruko_mode.value,
        capabilities=_CAPABILITY_REGISTRY,
    )
