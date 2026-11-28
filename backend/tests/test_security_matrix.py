"""Cross-account authorization test matrix (Section 68)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _setup_actor(app: object, username: str, role: str) -> tuple[TestClient, str]:
    c = TestClient(app)  # type: ignore[arg-type]
    c.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": username,
            "password": "matrix security passphrase 2026",
            "role": role,
        },
    )
    c.post(
        "/api/auth/login",
        json={"username": username, "password": "matrix security passphrase 2026"},
    )
    csrf = c.get("/api/auth/csrf").json()["csrf_token"]
    return c, csrf


def test_cross_account_authorization_matrix(client: TestClient) -> None:
    elder_a, csrf_ea = _setup_actor(client.app, "mx_elder_a", "elder")
    elder_b, csrf_eb = _setup_actor(client.app, "mx_elder_b", "elder")
    guard_a, csrf_ga = _setup_actor(client.app, "mx_guard_a", "guardian")
    guard_b, csrf_gb = _setup_actor(client.app, "mx_guard_b", "guardian")
    guard_pending, csrf_gp = _setup_actor(client.app, "mx_guard_pending", "guardian")
    guard_revoked, csrf_gr = _setup_actor(client.app, "mx_guard_revoked", "guardian")
    anon = TestClient(client.app)  # type: ignore[arg-type]

    # Elder A creates contact, consent, and protection session
    contact_id = elder_a.post(
        "/api/trusted-contacts",
        json={"display_name": "Son", "relationship": "Family", "phone_number": "+919811112222"},
        headers={"X-CSRF-Token": csrf_ea},
    ).json()["id"]
    elder_a.patch(
        "/api/consents/guardian_risk_alerts",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers={"X-CSRF-Token": csrf_ea},
    )
    session_id = elder_a.post(
        "/api/sessions",
        json={"preferred_locale": "en-IN"},
        headers={"X-CSRF-Token": csrf_ea},
    ).json()["id"]

    # Link & approve Guardian A
    code_a = elder_a.post("/api/guardians/invites", headers={"X-CSRF-Token": csrf_ea}).json()[
        "code"
    ]
    link_a = guard_a.post(
        "/api/guardians/pair", json={"code": code_a}, headers={"X-CSRF-Token": csrf_ga}
    ).json()["id"]
    elder_a.post(
        f"/api/guardians/links/{link_a}/approve",
        json={"permissions": ["view_session_status"]},
        headers={"X-CSRF-Token": csrf_ea},
    )

    # Pending Guardian (not approved)
    code_p = elder_a.post("/api/guardians/invites", headers={"X-CSRF-Token": csrf_ea}).json()[
        "code"
    ]
    link_p = guard_pending.post(
        "/api/guardians/pair", json={"code": code_p}, headers={"X-CSRF-Token": csrf_gp}
    ).json()["id"]

    # Revoked Guardian (approved then revoked)
    code_r = elder_a.post("/api/guardians/invites", headers={"X-CSRF-Token": csrf_ea}).json()[
        "code"
    ]
    link_r = guard_revoked.post(
        "/api/guardians/pair", json={"code": code_r}, headers={"X-CSRF-Token": csrf_gr}
    ).json()["id"]
    elder_a.post(
        f"/api/guardians/links/{link_r}/approve",
        json={"permissions": ["view_session_status"]},
        headers={"X-CSRF-Token": csrf_ea},
    )
    elder_a.delete(f"/api/guardians/links/{link_r}", headers={"X-CSRF-Token": csrf_ea})

    # 1. Unauthenticated rejected everywhere
    assert anon.get("/api/auth/me").status_code == 401
    assert anon.get("/api/trusted-contacts").status_code == 401
    assert anon.get(f"/api/sessions/{session_id}").status_code == 401

    # 2. Elder B cannot access or mutate Elder A's resources
    assert elder_b.get(f"/api/trusted-contacts/{contact_id}").status_code == 404
    assert (
        elder_b.patch(
            f"/api/trusted-contacts/{contact_id}",
            json={"display_name": "Hijack"},
            headers={"X-CSRF-Token": csrf_eb},
        ).status_code
        == 404
    )
    assert (
        elder_b.post(
            f"/api/guardians/links/{link_p}/approve",
            headers={"X-CSRF-Token": csrf_eb},
        ).status_code
        == 403
    )
    assert (
        elder_b.patch(
            f"/api/guardians/links/{link_a}/permissions",
            json={"permissions": []},
            headers={"X-CSRF-Token": csrf_eb},
        ).status_code
        == 403
    )
    assert elder_b.get(f"/api/sessions/{session_id}").status_code == 404
    assert (
        elder_b.post(
            f"/api/sessions/{session_id}/end", headers={"X-CSRF-Token": csrf_eb}
        ).status_code
        == 403
    )

    # 3. Guardian A (active with view_session_status) CAN view/join session, CANNOT read contacts
    assert guard_a.get(f"/api/sessions/{session_id}").status_code == 200
    assert (
        guard_a.post(
            f"/api/sessions/{session_id}/join", headers={"X-CSRF-Token": csrf_ga}
        ).status_code
        == 200
    )
    assert guard_a.get("/api/trusted-contacts").status_code == 403

    # 4. Unrelated Guardian B, Pending Guardian, and Revoked Guardian CANNOT access session
    for bad_client, bad_csrf in (
        (guard_b, csrf_gb),
        (guard_pending, csrf_gp),
        (guard_revoked, csrf_gr),
    ):
        assert bad_client.get(f"/api/sessions/{session_id}").status_code == 404
        assert (
            bad_client.post(
                f"/api/sessions/{session_id}/join", headers={"X-CSRF-Token": bad_csrf}
            ).status_code
            == 403
        )
