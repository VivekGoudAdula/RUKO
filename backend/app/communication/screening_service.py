"""RUKO Communication — Local trusted-contact screening for incoming calls."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.communication.call_state import ScreeningStatus
from app.core.exceptions import RukoError
from app.domains.contacts.normalization import normalize_phone_number
from app.domains.contacts.service import find_trusted_contact


@dataclass(frozen=True)
class ScreeningResult:
    status: ScreeningStatus
    matched_contact_name: str | None
    matched_contact_relationship: str | None
    caller_phone_last_four: str | None


def screen_caller(
    db: Session,
    *,
    recipient_user_id: str,
    caller_phone_number: str | None,
) -> ScreeningResult:
    """
    Screen unverified caller-supplied phone metadata against recipient's trusted contacts.

    Reuses Module 02 E.164 normalization and keyed HMAC-SHA256 fingerprint lookup.
    """
    if not caller_phone_number or not caller_phone_number.strip():
        return ScreeningResult(
            status=ScreeningStatus.CALLER_INFO_UNAVAILABLE,
            matched_contact_name=None,
            matched_contact_relationship=None,
            caller_phone_last_four=None,
        )

    try:
        normalized_e164, last_four = normalize_phone_number(caller_phone_number)
    except RukoError:
        return ScreeningResult(
            status=ScreeningStatus.CALLER_INFO_UNAVAILABLE,
            matched_contact_name=None,
            matched_contact_relationship=None,
            caller_phone_last_four=None,
        )

    match = find_trusted_contact(
        db,
        owner_id=recipient_user_id,
        normalized_phone=normalized_e164,
    )
    if match is not None:
        return ScreeningResult(
            status=ScreeningStatus.FAMILIAR_CONTACT,
            matched_contact_name=match.display_name,
            matched_contact_relationship=match.relationship,
            caller_phone_last_four=last_four,
        )

    return ScreeningResult(
        status=ScreeningStatus.UNRECOGNIZED_CALLER,
        matched_contact_name=None,
        matched_contact_relationship=None,
        caller_phone_last_four=last_four,
    )
