"""
RUKO Security — Cryptographic token & pairing-code generation and hashing.
"""

from __future__ import annotations

import hashlib
import secrets

# Unambiguous 32-character alphabet (omits 0/O, 1/I/L).
_PAIRING_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def generate_opaque_token() -> str:
    """Generate a URL-safe random token with 256 bits of entropy."""
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest of a high-entropy random token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_pairing_code() -> str:
    """Generate an 8-character human-readable pairing code (XXXX-XXXX)."""
    chars = [secrets.choice(_PAIRING_ALPHABET) for _ in range(8)]
    return f"{''.join(chars[:4])}-{''.join(chars[4:])}"


def normalize_pairing_code(raw_code: str) -> str:
    """Normalize user-entered pairing code (uppercase, strip hyphens/spaces)."""
    cleaned = "".join(ch for ch in raw_code.upper() if ch.isalnum())
    return cleaned
