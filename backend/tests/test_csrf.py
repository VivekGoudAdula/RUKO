"""Tests for Submodule 02.2 — CSRF, Origin validation, and production cookie checks."""

from __future__ import annotations

import pytest
from app.core.config import Settings
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_csrf_missing_wrong_and_cross_session_rejected(client: TestClient) -> None:
    with TestClient(client.app) as c1, TestClient(client.app) as c2:  # type: ignore[arg-type]
        c1.post(
            "/api/auth/register",
            json={
                "username": "csrf_user_1",
                "display_name": "CSRF One",
                "password": "csrf test passphrase 2026",
                "role": "elder",
            },
        )
        c1.post(
            "/api/auth/login",
            json={"username": "csrf_user_1", "password": "csrf test passphrase 2026"},
        )
        csrf1 = c1.get("/api/auth/csrf").json()["csrf_token"]

        c2.post(
            "/api/auth/register",
            json={
                "username": "csrf_user_2",
                "display_name": "CSRF Two",
                "password": "csrf test passphrase 2026",
                "role": "elder",
            },
        )
        c2.post(
            "/api/auth/login",
            json={"username": "csrf_user_2", "password": "csrf test passphrase 2026"},
        )
        csrf2 = c2.get("/api/auth/csrf").json()["csrf_token"]

        # Missing CSRF
        missing = c1.patch("/api/users/me", json={"display_name": "Nope"})
        assert missing.status_code == 403
        assert missing.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

        # Wrong CSRF
        wrong = c1.patch(
            "/api/users/me",
            json={"display_name": "Nope"},
            headers={"X-CSRF-Token": "invalid-token"},
        )
        assert wrong.status_code == 403

        # Cross-session CSRF
        cross = c1.patch(
            "/api/users/me",
            json={"display_name": "Nope"},
            headers={"X-CSRF-Token": csrf2},
        )
        assert cross.status_code == 403

        # Cross-origin Origin rejected
        bad_origin = c1.patch(
            "/api/users/me",
            json={"display_name": "Nope"},
            headers={"X-CSRF-Token": csrf1, "Origin": "https://evil.example.com"},
        )
        assert bad_origin.status_code == 403
        assert bad_origin.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

        # Valid CSRF + allowed origin succeeds
        ok = c1.patch(
            "/api/users/me",
            json={"display_name": "Verified Name"},
            headers={"X-CSRF-Token": csrf1},
        )
        assert ok.status_code == 200


def test_login_cross_origin_rejected(client: TestClient) -> None:
    res = client.post(
        "/api/auth/login",
        json={"username": "csrf_user_1", "password": "csrf test passphrase 2026"},
        headers={"Origin": "https://attacker.invalid"},
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"


def test_production_mode_rejects_insecure_cookies() -> None:
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("RUKO_MODE", "production")
        mp.setenv("RUKO_COOKIE_SECURE", "false")
        with pytest.raises(ValidationError):
            Settings()
