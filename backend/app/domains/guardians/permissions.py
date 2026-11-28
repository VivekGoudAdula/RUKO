"""RUKO Guardians — Permission scopes and least-privilege defaults."""

from __future__ import annotations

from enum import Enum


class GuardianPermission(str, Enum):
    """Explicit permission scopes an elder can grant to an approved guardian."""

    receive_risk_alerts = "receive_risk_alerts"
    view_session_status = "view_session_status"
    view_incident_summary = "view_incident_summary"
    acknowledge_alerts = "acknowledge_alerts"
    request_safety_check = "request_safety_check"


DEFAULT_GUARDIAN_PERMISSIONS: list[GuardianPermission] = [
    GuardianPermission.receive_risk_alerts,
    GuardianPermission.view_session_status,
]


def normalize_permissions(perms: list[GuardianPermission]) -> list[str]:
    """Deduplicate and sort permission identifiers deterministically."""
    return sorted({p.value for p in perms})
