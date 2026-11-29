"""
RUKO Security — Installation-level secret management.

Generates a cryptographically secure 32-byte installation secret on first
initialization and persists it outside Git and Docker images.

Provides domain-separated HMAC-SHA256 derivation for:
  - Pairing-code digests
  - Normalized telephone-number fingerprints
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from pathlib import Path

from app.core.config import settings

_INSTALLATION_KEY: bytes | None = None
_KEY_BYTES = 32


def resolve_installation_key_path(
    database_url: str | None = None,
    explicit_path: str | None = None,
) -> Path | None:
    """
    Determine where the installation key is persisted.

    Returns None only for in-memory SQLite databases when no explicit path is set.
    """
    override = explicit_path or settings.ruko_installation_key_path
    if override:
        return Path(override)

    url = database_url or settings.ruko_database_url
    if url in ("sqlite://", "sqlite:///:memory:"):
        return None
    if url.startswith("sqlite:///"):
        db_path = Path(url.removeprefix("sqlite:///"))
        return db_path.parent / ".ruko_installation.key"
    return Path("./data/.ruko_installation.key")


def init_installation_key(
    database_url: str | None = None,
    explicit_path: str | None = None,
    *,
    fail_if_db_has_records: bool = False,
) -> bytes:
    """
    Load an existing installation key or atomically create one on fresh install.

    Raises RuntimeError if an existing database already contains keyed records
    but the installation key file is missing or corrupt.
    """
    global _INSTALLATION_KEY
    key_path = resolve_installation_key_path(database_url, explicit_path)

    if key_path is None:
        if _INSTALLATION_KEY is None:
            _INSTALLATION_KEY = secrets.token_bytes(_KEY_BYTES)
        return _INSTALLATION_KEY

    if key_path.exists():
        raw = key_path.read_bytes()
        if len(raw) != _KEY_BYTES:
            raise RuntimeError(
                "Installation key file is corrupt or has invalid length. "
                "Cannot safely initialize cryptographic fingerprints."
            )
        _INSTALLATION_KEY = raw
        return raw

    if fail_if_db_has_records:
        raise RuntimeError(
            "Existing database requires its original installation key, "
            "but the installation key file is missing."
        )

    key_path.parent.mkdir(parents=True, exist_ok=True)
    new_key = secrets.token_bytes(_KEY_BYTES)
    tmp_path = key_path.with_suffix(".key.tmp")

    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0)
    fd = os.open(str(tmp_path), flags, 0o600)
    try:
        os.write(fd, new_key)
    finally:
        os.close(fd)

    tmp_path.replace(key_path)
    try:
        key_path.chmod(0o600)
    except OSError:
        # Windows ACLs may ignore POSIX chmod; atomic file creation still holds.
        pass

    _INSTALLATION_KEY = new_key
    return new_key


def get_installation_key() -> bytes:
    """Return the active installation key, initializing if needed."""
    if _INSTALLATION_KEY is None:
        return init_installation_key()
    return _INSTALLATION_KEY


def set_installation_key_for_tests(key: bytes | None) -> None:
    """Test helper to reset or inject an installation key in isolated tests."""
    global _INSTALLATION_KEY
    _INSTALLATION_KEY = key


def _domain_hmac(domain: bytes, payload: str) -> str:
    """Compute a domain-separated HMAC-SHA256 hex digest."""
    master = get_installation_key()
    subkey = hmac.new(master, domain, hashlib.sha256).digest()
    return hmac.new(subkey, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def hmac_pairing_code(normalized_code: str) -> str:
    """Derive keyed HMAC digest for a normalized pairing code."""
    return _domain_hmac(b"ruko:pairing-code:v1", normalized_code)


def hmac_phone_number(e164_phone: str) -> str:
    """Derive keyed HMAC fingerprint for an E.164 normalized phone number."""
    return _domain_hmac(b"ruko:trusted-contact-phone:v1", e164_phone)
