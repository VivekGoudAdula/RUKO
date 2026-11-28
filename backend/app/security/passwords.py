"""
RUKO Security — Argon2id password hashing and verification.

Uses argon2-cffi with bounded concurrency to prevent CPU/memory exhaustion
under concurrent login/registration bursts, plus a dummy hash path to reduce
timing side-channels on nonexistent usernames.
"""

from __future__ import annotations

import threading

from app.core.config import settings
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# Bound concurrent Argon2id operations so expensive KDFs cannot exhaust resources.
_KDF_SEMAPHORE = threading.BoundedSemaphore(4)

_DUMMY_PASSWORD = "ruko-dummy-timing-guard-passphrase-00"
_DUMMY_HASH: str | None = None


def _get_hasher() -> PasswordHasher:
    return PasswordHasher(
        time_cost=settings.ruko_argon2_time_cost,
        memory_cost=settings.ruko_argon2_memory_cost,
        parallelism=settings.ruko_argon2_parallelism,
        hash_len=32,
        salt_len=16,
        type=Type.ID,
    )


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    hasher = _get_hasher()
    with _KDF_SEMAPHORE:
        return hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against an Argon2id hash in constant time."""
    hasher = _get_hasher()
    with _KDF_SEMAPHORE:
        try:
            return hasher.verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False


def needs_rehash(password_hash: str) -> bool:
    """Return True if stored hash parameters are weaker than current settings."""
    try:
        return _get_hasher().check_needs_rehash(password_hash)
    except InvalidHashError:
        return False


def verify_dummy_password(password: str) -> None:
    """Execute a full Argon2id verification to equalize nonexistent-user timing."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password(_DUMMY_PASSWORD)
    verify_password(_DUMMY_HASH, password)
