"""Tests for Submodules 02.4 & 02.5 — Trusted Contacts, Consent, and Protection Sessions."""

from __future__ import annotations

from app.database.session import get_session_factory
from app.domains.contacts.service import find_trusted_contact
from app.domains.identity.service import UserRole
from fastapi.testclient import TestClient


def _auth_client(app: object, username: str, role: str) -> tuple[TestClient, str, str]:
    c = TestClient(app)  # type: ignore[arg-type]
    reg = c.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": username.title(),
            "password": "contacts consent session 2026",
            "role": role,
        },
    )
    user_id = reg.json()["id"]
    c.post(
        "/api/auth/login",
        json={"username": username, "password": "contacts consent session 2026"},
    )
    csrf = c.get("/api/auth/csrf").json()["csrf_token"]
    return c, csrf, user_id


def test_trusted_contacts_normalization_dedup_masking_and_lookup(
    client: TestClient,
) -> None:
    elder, csrf, elder_id = _auth_client(client.app, "contact_elder_1", UserRole.elder.value)

    # Create Indian number
    created = elder.post(
        "/api/trusted-contacts",
        json={
            "display_name": "Daughter",
            "relationship": "Family",
            "phone_number": "+91 98765 43210",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert created.status_code == 201
    contact = created.json()
    assert contact["masked_phone"] == "••••••3210"
    assert "9876543210" not in created.text
    assert "fingerprint" not in created.text

    # Equivalent representation (09876543210) detected as duplicate
    dup = elder.post(
        "/api/trusted-contacts",
        json={
            "display_name": "Daughter Alt",
            "relationship": "Family",
            "phone_number": "09876543210",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "CONTACT_ALREADY_EXISTS"

    # Invalid phone rejected without leaking submitted string
    bad = elder.post(
        "/api/trusted-contacts",
        json={
            "display_name": "Bad",
            "relationship": "Other",
            "phone_number": "123-not-a-phone-999",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert bad.status_code == 400
    assert "123-not-a-phone-999" not in bad.text

    # Internal matching helper works for E.164
    with get_session_factory()() as db:
        matched = find_trusted_contact(db, owner_id=elder_id, normalized_phone="+919876543210")
        assert matched is not None
        assert matched.display_name == "Daughter"

    # Update & delete
    upd = elder.patch(
        f"/api/trusted-contacts/{contact['id']}",
        json={"display_name": "Elder Daughter", "phone_number": "+1 415 555 0199"},
        headers={"X-CSRF-Token": csrf},
    )
    assert upd.status_code == 200
    assert upd.json()["masked_phone"] == "••••••0199"

    deleted = elder.delete(
        f"/api/trusted-contacts/{contact['id']}",
        headers={"X-CSRF-Token": csrf},
    )
    assert deleted.status_code == 204


def test_consent_defaults_history_and_protection_session_lifecycle(
    client: TestClient,
) -> None:
    elder, e_csrf, _ = _auth_client(client.app, "session_elder_1", "elder")
    guardian, g_csrf, _ = _auth_client(client.app, "session_guard_1", "guardian")

    # Privacy-preserving defaults: all False
    defaults = elder.get("/api/consents").json()["consents"]
    assert all(item["granted"] is False for item in defaults)

    # Create session (created state)
    sess = elder.post(
        "/api/sessions",
        json={"preferred_locale": "te-IN", "monitoring_requested": True},
        headers={"X-CSRF-Token": e_csrf},
    )
    assert sess.status_code == 201
    sid = sess.json()["id"]
    assert sess.json()["status"] == "created"

    # Marking ready without protection_monitoring consent fails with CONSENT_REQUIRED
    not_ready = elder.post(f"/api/sessions/{sid}/ready", headers={"X-CSRF-Token": e_csrf})
    assert not_ready.status_code == 403
    assert not_ready.json()["error"]["code"] == "CONSENT_REQUIRED"

    # Grant protection_monitoring & guardian_risk_alerts
    elder.patch(
        "/api/consents/protection_monitoring",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers={"X-CSRF-Token": e_csrf},
    )
    elder.patch(
        "/api/consents/guardian_risk_alerts",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers={"X-CSRF-Token": e_csrf},
    )

    ready = elder.post(f"/api/sessions/{sid}/ready", headers={"X-CSRF-Token": e_csrf})
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"

    # Pair & approve guardian with view_session_status
    code = elder.post("/api/guardians/invites", headers={"X-CSRF-Token": e_csrf}).json()["code"]
    link_id = guardian.post(
        "/api/guardians/pair",
        json={"code": code},
        headers={"X-CSRF-Token": g_csrf},
    ).json()["id"]
    elder.post(
        f"/api/guardians/links/{link_id}/approve",
        json={"permissions": ["view_session_status", "receive_risk_alerts"]},
        headers={"X-CSRF-Token": e_csrf},
    )

    # Guardian can join & leave
    joined = guardian.post(f"/api/sessions/{sid}/join", headers={"X-CSRF-Token": g_csrf})
    assert joined.status_code == 200
    assert len(joined.json()["participants"]) == 2

    # Revoking guardian_risk_alerts blocks subsequent guardian session access
    elder.patch(
        "/api/consents/guardian_risk_alerts",
        json={"granted": False, "policy_version": "prototype-v1"},
        headers={"X-CSRF-Token": e_csrf},
    )
    assert guardian.get(f"/api/sessions/{sid}").status_code == 404

    # History preserves grant + revocation
    history = elder.get("/api/consents/history").json()["history"]
    assert len(history) >= 3

    # End session -> cannot reopen
    ended = elder.post(f"/api/sessions/{sid}/end", headers={"X-CSRF-Token": e_csrf})
    assert ended.status_code == 200
    assert ended.json()["status"] == "ended"

    reopen = elder.post(f"/api/sessions/{sid}/ready", headers={"X-CSRF-Token": e_csrf})
    assert reopen.status_code == 409
    assert reopen.json()["error"]["code"] == "INVALID_SESSION_TRANSITION"
