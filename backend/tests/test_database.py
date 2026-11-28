"""Tests for Submodule 02.6 — Alembic migrations, SQLite constraints, and persistence."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.database.engine import build_engine
from app.database.migrations import run_startup_migrations
from app.security.installation_keys import (
    hmac_phone_number,
    init_installation_key,
    set_installation_key_for_tests,
)
from sqlalchemy import text


def test_alembic_fresh_migration_and_idempotent_rerun(tmp_path: Path) -> None:
    db_file = tmp_path / "fresh_migration.db"
    db_url = f"sqlite:///{db_file}"
    engine = build_engine(db_url)

    run_startup_migrations(engine, db_url)
    # Re-running must be safe and non-destructive.
    run_startup_migrations(engine, db_url)

    with engine.connect() as conn:
        fk_state = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
        assert fk_state == 1
        tables = {
            row[0]
            for row in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            ).fetchall()
        }
    engine.dispose()

    expected = {
        "users",
        "auth_sessions",
        "pairing_invites",
        "guardian_links",
        "trusted_contacts",
        "consent_records",
        "protection_sessions",
        "protection_participants",
        "audit_events",
        "alembic_version",
    }
    assert expected.issubset(tables)


def test_installation_key_persistence_and_missing_key_failure(tmp_path: Path) -> None:
    db_file = tmp_path / "persist.db"
    key_file = tmp_path / ".ruko_installation.key"
    db_url = f"sqlite:///{db_file}"

    try:
        set_installation_key_for_tests(None)
        init_installation_key(db_url, str(key_file))
        fp_before = hmac_phone_number("+919876543210")
        assert key_file.exists()

        # Reload after simulated restart -> fingerprint identical
        set_installation_key_for_tests(None)
        init_installation_key(db_url, str(key_file), fail_if_db_has_records=True)
        fp_after = hmac_phone_number("+919876543210")
        assert fp_before == fp_after

        # Missing key when existing DB has records must fail safely
        key_file.unlink()
        set_installation_key_for_tests(None)
        with pytest.raises(RuntimeError, match="original installation key"):
            init_installation_key(db_url, str(key_file), fail_if_db_has_records=True)
    finally:
        set_installation_key_for_tests(None)
