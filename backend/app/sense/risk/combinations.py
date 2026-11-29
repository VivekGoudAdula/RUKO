"""RUKO Sense — High-risk behavioural combination rules and scenario categorization."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CombinationMatch:
    code: str
    bonus: int
    category: str


def evaluate_combinations(active_signals: dict[str, float]) -> tuple[int, str, list[str]]:
    """
    Detect coercive multi-signal combinations and infer a non-definitive
    suspected manipulation category. Prevents double-counting correlated cues.
    """
    present = {sig for sig, w in active_signals.items() if w >= 0.35}
    matches: list[CombinationMatch] = []

    if {"authority_claim", "arrest_threat", "money_demand"} <= present:
        matches.append(CombinationMatch("combo_digital_arrest_extortion", 22, "digital_arrest"))
    elif {"authority_claim", "arrest_threat"} <= present:
        matches.append(CombinationMatch("combo_authority_arrest_threat", 14, "digital_arrest"))

    if {"secrecy", "isolation", "stay_on_line"} <= present:
        matches.append(CombinationMatch("combo_coercive_isolation", 18, "coercive_isolation"))
    elif {"secrecy", "isolation"} <= present or {"secrecy", "stay_on_line"} <= present:
        matches.append(CombinationMatch("combo_secrecy_pressure", 10, "coercive_isolation"))

    if {"credential_request", "urgency"} <= present:
        matches.append(
            CombinationMatch("combo_urgent_credential_request", 18, "bank_otp_impersonation")
        )

    if {"impersonation_claim", "emotional_manipulation", "money_demand"} <= present:
        matches.append(CombinationMatch("combo_relative_emergency", 20, "relative_emergency"))

    if {"remote_access_request", "verification_blocking"} <= present:
        matches.append(
            CombinationMatch("combo_remote_access_obstruction", 20, "remote_access_scam")
        )

    if not matches:
        if "remote_access_request" in present:
            return 0, "remote_access_scam", []
        if "credential_request" in present:
            return 0, "bank_otp_impersonation", []
        if "arrest_threat" in present:
            return 0, "digital_arrest", []
        if "money_demand" in present:
            return 0, "financial_pressure", []
        return 0, "none", []

    # Cap total combination bonus to avoid runaway inflation from overlapping rules.
    total_bonus = min(28, sum(m.bonus for m in matches))
    primary_category = matches[0].category
    codes = [m.code for m in matches]
    return total_bonus, primary_category, codes
