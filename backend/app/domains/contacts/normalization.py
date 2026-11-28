"""RUKO Contacts — Phone-number normalization using `phonenumbers`."""

from __future__ import annotations

import phonenumbers
from app.core.exceptions import BadRequestError
from phonenumbers import NumberParseException


def normalize_phone_number(raw_phone: str, default_region: str = "IN") -> tuple[str, str]:
    """
    Validate and normalize a telephone number to E.164.

    Returns `(e164_number, last_four_digits)`.
    Never includes the raw submitted number in raised error messages.
    """
    cleaned = raw_phone.strip()
    if not cleaned or len(cleaned) > 32:
        raise BadRequestError("Please enter a valid telephone number.")

    try:
        parsed = phonenumbers.parse(cleaned, default_region)
    except NumberParseException as exc:
        raise BadRequestError("Please enter a valid telephone number.") from exc

    if not phonenumbers.is_valid_number(parsed):
        raise BadRequestError("Please enter a valid telephone number.")

    e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    digits_only = "".join(ch for ch in e164 if ch.isdigit())
    last_four = digits_only[-4:] if len(digits_only) >= 4 else digits_only
    return e164, last_four


def mask_phone_last_four(last_four: str) -> str:
    """Return a masked display string such as `••••••3210`."""
    return f"••••••{last_four}"
