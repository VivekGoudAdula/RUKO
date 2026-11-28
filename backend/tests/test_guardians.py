"""Tests for Submodule 02.3 — Two-stage Guardian Pairing, Permissions, and Concurrency."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from app.database.models.pairing_invite import PairingInvite
from app.database.session import get_session_factory
from app.utils.timestamps import utcnow
from fastapi.testclient import TestClient


def _login_new_user(app: object, username: str, role: str) -> tuple[TestClient, str]:
    c = TestClient(app)  # type: ignore[arg-type]
    c.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": username.title(),
            "password": "pairing test passphrase 2026",
            "role": role,
        },
    )
    c.post(
        "/api/auth/login",
        json={"username": username, "password": "pairing test passphrase 2026"},
    )
    csrf = c.get("/api/auth/csrf").json()["csrf_token"]
    return c, csrf


def test_two_stage_pairing_approval_permissions_and_revocation(
    client: TestClient,
) -> None:
    elder, elder_csrf = _login_new_user(client.app, "pair_elder_1", "elder")
    guardian, guardian_csrf = _login_new_user(client.app, "pair_guard_1", "guardian")

    # Guardian cannot create an elder invite
    bad_inv = guardian.post("/api/guardians/invites", headers={"X-CSRF-Token": guardian_csrf})
    assert bad_inv.status_code == 403

    # Elder creates invite; code returned once, redacted in list
    inv = elder.post("/api/guardians/invites", headers={"X-CSRF-Token": elder_csrf})
    assert inv.status_code == 201
    code = inv.json()["code"]
    invite_id = inv.json()["invite_id"]

    inv_list = elder.get("/api/guardians/invites").json()["invites"]
    assert all("code" not in item for item in inv_list)

    # Guardian redeems -> pending link (no active access yet)
    redeem = guardian.post(
        "/api/guardians/pair",
        json={"code": code},
        headers={"X-CSRF-Token": guardian_csrf},
    )
    assert redeem.status_code == 201
    link_id = redeem.json()["id"]
    assert redeem.json()["status"] == "pending"
    assert redeem.json()["permissions"] == []

    # Reused code rejected
    reuse = guardian.post(
        "/api/guardians/pair",
        json={"code": code},
        headers={"X-CSRF-Token": guardian_csrf},
    )
    assert reuse.status_code == 409

    # Guardian cannot approve or modify permissions
    assert (
        guardian.post(
            f"/api/guardians/links/{link_id}/approve",
            headers={"X-CSRF-Token": guardian_csrf},
        ).status_code
        == 403
    )

    # Elder approves with explicit permissions
    approve = elder.post(
        f"/api/guardians/links/{link_id}/approve",
        json={"permissions": ["receive_risk_alerts", "view_session_status"]},
        headers={"X-CSRF-Token": elder_csrf},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "active"
    assert set(approve.json()["permissions"]) == {
        "receive_risk_alerts",
        "view_session_status",
    }

    # Elder updates permissions
    upd = elder.patch(
        f"/api/guardians/links/{link_id}/permissions",
        json={"permissions": ["receive_risk_alerts"]},
        headers={"X-CSRF-Token": elder_csrf},
    )
    assert upd.status_code == 200
    assert upd.json()["permissions"] == ["receive_risk_alerts"]

    # Revoke invite (no-op if already claimed) and revoke link
    elder.delete(f"/api/guardians/invites/{invite_id}", headers={"X-CSRF-Token": elder_csrf})
    rev = elder.delete(f"/api/guardians/links/{link_id}", headers={"X-CSRF-Token": elder_csrf})
    assert rev.status_code == 204
    link_after = guardian.get(f"/api/guardians/links/{link_id}").json()
    assert link_after["status"] == "revoked"


def test_expired_and_revoked_invites_rejected(client: TestClient) -> None:
    elder, elder_csrf = _login_new_user(client.app, "pair_elder_exp", "elder")
    guardian, guardian_csrf = _login_new_user(client.app, "pair_guard_exp", "guardian")

    inv1 = elder.post("/api/guardians/invites", headers={"X-CSRF-Token": elder_csrf}).json()
    elder.delete(
        f"/api/guardians/invites/{inv1['invite_id']}",
        headers={"X-CSRF-Token": elder_csrf},
    )
    r1 = guardian.post(
        "/api/guardians/pair",
        json={"code": inv1["code"]},
        headers={"X-CSRF-Token": guardian_csrf},
    )
    assert r1.status_code == 409
    assert r1.json()["error"]["code"] == "PAIRING_CODE_REVOKED"

    inv2 = elder.post("/api/guardians/invites", headers={"X-CSRF-Token": elder_csrf}).json()
    with get_session_factory()() as db:
        row = db.query(PairingInvite).filter(PairingInvite.id == inv2["invite_id"]).one()
        row.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()

    r2 = guardian.post(
        "/api/guardians/pair",
        json={"code": inv2["code"]},
        headers={"X-CSRF-Token": guardian_csrf},
    )
    assert r2.status_code == 409
    assert r2.json()["error"]["code"] == "PAIRING_CODE_EXPIRED"


def test_concurrent_pairing_redemption_allows_at_most_one_claim(
    client: TestClient,
) -> None:
    elder, elder_csrf = _login_new_user(client.app, "pair_elder_race", "elder")
    code = elder.post("/api/guardians/invites", headers={"X-CSRF-Token": elder_csrf}).json()["code"]

    guardians = [_login_new_user(client.app, f"race_guard_{i}", "guardian") for i in range(4)]

    def _attempt(item: tuple[TestClient, str]) -> int:
        c, csrf = item
        res = c.post(
            "/api/guardians/pair",
            json={"code": code},
            headers={"X-CSRF-Token": csrf},
        )
        return res.status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        statuses = list(pool.map(_attempt, guardians))

    assert statuses.count(201) == 1
    assert all(s in (201, 409) for s in statuses)
