"""RUKO Rescue — Centralized sensitive-data redaction service."""

from __future__ import annotations

import re

# Convert Indic decimal digits (Devanagari, Bengali, Tamil, Telugu) to ASCII before pattern matching.
_INDIC_ZERO_BASES = (0x0966, 0x09E6, 0x0BE6, 0x0C66)


def _normalize_digits(text: str) -> str:
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        replaced = False
        for base in _INDIC_ZERO_BASES:
            if base <= code <= base + 9:
                out.append(chr(ord("0") + (code - base)))
                replaced = True
                break
        if not replaced:
            out.append(ch)
    return "".join(out)


_OTP_AFTER_RE = re.compile(
    r"(\b(?:otp|one[\s-]*time[\s-]*password|verification\s*code|passcode)\b[\s:,\-is]{0,16})(\d{4,8}\b)",
    re.IGNORECASE,
)
_OTP_BEFORE_RE = re.compile(
    r"(\b\d{4,8})(\s+(?:is\s+(?:the\s+|my\s+)?)?(?:otp|verification\s*code)\b)",
    re.IGNORECASE,
)
_PIN_RE = re.compile(
    r"(\b(?:upi\s*pin|atm\s*pin|mpin|pin(?:\s*number)?)\b[\s:,\-is]{0,16})(\d{4,6}\b)",
    re.IGNORECASE,
)
_CVV_RE = re.compile(
    r"(\b(?:cvv|cvc)\b[\s:,\-is]{0,12})(\d{3,4}\b)",
    re.IGNORECASE,
)
_PASSWORD_RE = re.compile(
    r"(\b(?:password|netbanking\s*password|passphrase)\b[\s:,\-is]{0,12})([^\s,;]{4,32})",
    re.IGNORECASE,
)
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]\d{4}[\s-]\d{4}\b|\b\d{12}\b")
_CARD_RE = re.compile(r"\b(?:\d{4}[\s-]?){3,4}\d{1,4}\b")
_ACCOUNT_RE = re.compile(
    r"(\b(?:account(?:\s*no\.?|\s*number)?|a/c)\b[\s:,\-is]{0,16})(\d{9,18}\b)",
    re.IGNORECASE,
)
_PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?\b[6-9]\d{9}\b")
_UPI_ID_RE = re.compile(r"\b[a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,}\b")


def redact_sensitive_text(raw_text: str) -> str:
    """
    Redact contextual OTPs, PINs, CVVs, passwords, Aadhaar-like numbers,
    payment cards, bank accounts, phone numbers, and UPI IDs while preserving
    ordinary non-sensitive amounts (e.g., '50000 rupees').
    """
    if not raw_text:
        return ""

    text = _normalize_digits(raw_text)
    text = _OTP_AFTER_RE.sub(r"\1[OTP REDACTED]", text)
    text = _OTP_BEFORE_RE.sub(r"[OTP REDACTED]\2", text)
    text = _PIN_RE.sub(r"\1[PIN REDACTED]", text)
    text = _CVV_RE.sub(r"\1[CVV REDACTED]", text)
    text = _PASSWORD_RE.sub(r"\1[PASSWORD REDACTED]", text)
    text = _CARD_RE.sub("[CARD REDACTED]", text)
    text = _AADHAAR_RE.sub("[AADHAAR REDACTED]", text)
    text = _ACCOUNT_RE.sub(r"\1[ACCOUNT REDACTED]", text)
    text = _PHONE_RE.sub("[PHONE REDACTED]", text)
    text = _UPI_ID_RE.sub("[UPI ID REDACTED]", text)
    return text
