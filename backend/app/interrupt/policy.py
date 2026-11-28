"""RUKO Interrupt — Deterministic explainable safety-policy engine."""

from __future__ import annotations

from dataclasses import dataclass

from app.interrupt.schemas import InterventionSeverity
from app.sense.schemas import RiskAssessment, RiskLevel, SignalCategory


@dataclass(frozen=True)
class PolicyDecision:
    should_intervene: bool
    message_id: str | None = None
    severity: InterventionSeverity = InterventionSeverity.INFO
    priority: int = 0
    recommended_action: str = "continue_monitoring"
    recommend_support: bool = False


def evaluate_intervention_policy(
    assessment: RiskAssessment,
    *,
    previous_high_risk: bool,
    auto_warning_count: int,
) -> PolicyDecision:
    """
    Select a fixed, reviewed warning category based on Sense risk level,
    detected behavioural signals, suspected category, and prior high-risk state.
    Never uses an LLM or declares a caller guilty.
    """
    if assessment.risk_level == RiskLevel.UNAVAILABLE:
        return PolicyDecision(
            should_intervene=True,
            message_id="analysis_unavailable",
            severity=InterventionSeverity.INFO,
            priority=40,
            recommended_action="show_unavailable_notice",
        )

    if assessment.risk_level == RiskLevel.UNCERTAIN:
        return PolicyDecision(
            should_intervene=False,
            message_id="analysis_uncertain",
            severity=InterventionSeverity.INFO,
            priority=20,
            recommended_action="show_uncertainty_notice",
        )

    if assessment.risk_level == RiskLevel.LOW:
        return PolicyDecision(
            should_intervene=False,
            recommended_action="continue_monitoring",
        )

    if assessment.risk_level == RiskLevel.ELEVATED:
        return PolicyDecision(
            should_intervene=True,
            message_id="general_caution",
            severity=InterventionSeverity.ELEVATED,
            priority=60,
            recommended_action="caution_and_verify",
        )

    # HIGH risk: select the most specific high-risk warning message.
    signals = set(assessment.signals)
    cat = assessment.suspected_category

    if previous_high_risk and auto_warning_count >= 2:
        return PolicyDecision(
            should_intervene=True,
            message_id="contact_family_recommendation",
            severity=InterventionSeverity.HIGH,
            priority=95,
            recommended_action="recommend_family_support",
            recommend_support=True,
        )

    if SignalCategory.CREDENTIAL_REQUEST in signals or cat == "bank_otp_impersonation":
        msg_id = "credential_warning"
    elif SignalCategory.REMOTE_ACCESS_REQUEST in signals or cat == "remote_access_scam":
        msg_id = "remote_access_warning"
    elif SignalCategory.ARREST_THREAT in signals or cat == "digital_arrest":
        msg_id = "digital_arrest_warning"
    elif cat == "relative_emergency":
        msg_id = "relative_verification_warning"
    elif SignalCategory.SECRECY in signals or SignalCategory.ISOLATION in signals:
        msg_id = "secrecy_warning"
    elif SignalCategory.MONEY_DEMAND in signals:
        msg_id = "money_transfer_warning"
    else:
        msg_id = "digital_arrest_warning"

    return PolicyDecision(
        should_intervene=True,
        message_id=msg_id,
        severity=InterventionSeverity.HIGH,
        priority=100,
        recommended_action="avoid_action_and_verify",
        recommend_support=previous_high_risk,
    )
