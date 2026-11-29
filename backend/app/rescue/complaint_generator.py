"""RUKO Rescue — Deterministic, factual, non-accusatory complaint narrative generator."""

from __future__ import annotations

from app.database.models.incident import Incident, IncidentReport
from app.rescue.redaction import redact_sensitive_text


def generate_complaint_narrative(*, incident: Incident, report: IncidentReport) -> str:
    """
    Build a concise first-person draft solely from authorized incident metadata
    and user-confirmed details. Never defaults unknown loss to zero or invents facts.
    """
    when_str = incident.started_at.strftime("%Y-%m-%d at %H:%M UTC")
    complainant = (report.complainant_name or "").strip() or "the complainant"
    claimed = (report.caller_claimed_identity or "").strip() or "an unverified identity"

    signals_str = (
        ", ".join(s.replace("_", " ") for s in incident.signal_codes)
        if incident.signal_codes
        else "no automated behavioural signals recorded"
    )
    actions_str = (
        "; ".join(incident.protective_actions)
        if incident.protective_actions
        else "automated protective monitoring was active"
    )

    lines = [
        f"On {when_str}, I ({complainant}) received a {incident.source_mode} call during which "
        f"the caller claimed {claimed}. The caller's identity has not been independently verified.",
        f"Automated RUKO analysis detected signs of possible manipulation involving: {signals_str} "
        f"(heuristic category: {incident.incident_category.replace('_', ' ')}). "
        f"Protective actions recorded: {actions_str}.",
    ]

    if (report.user_description or "").strip():
        lines.append(
            f"Complainant summary: {redact_sensitive_text((report.user_description or '').strip())}"
        )

    lines.append(
        f"Financial details confirmed by complainant — Money requested: {report.money_requested}; "
        f"Money transferred: {report.money_transferred}; "
        f"Confirmed loss amount: {report.confirmed_loss_amount}; "
        f"Transaction reference: {report.transaction_reference}."
    )
    lines.append(
        "I request that the relevant cybercrime authorities review this incident. "
        "Note: This is an AI-assisted, user-reviewed draft and not an official police record."
    )
    return "\n\n".join(lines)
