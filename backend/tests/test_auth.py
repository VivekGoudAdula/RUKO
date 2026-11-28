"""Tests for Submodules 02.1 & 02.2 — Registration, Argon2id, Sessions, and Throttling."""

from __future__ import annotations

from datetime import timedelta

from app.database.models.auth_session import AuthSession
from app.database.models.user import User
from app.database.session import get_session_factory
from app.security.tokens import hash_token
from app.utils.timestamps import utcnow
from fastapi.testclient import TestClient


def _register_and_login(
    client: TestClient,
    username: str,
    role: str = "elder",
    password: str = "calm voice defence 2026",
    locale: str = "en-IN",
) -> tuple[dict[str, object], str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": f"User {username}",
            "password": password,
            "role": role,
            "preferred_locale": locale,
        },
    )
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
    )
    assert login.status_code == 200, login.text
    csrf = client.get("/api/auth/csrf")
    assert csrf.status_code == 200
    return login.json(), str(csrf.json()["csrf_token"])


def test_registration_elder_and_guardian_and_normalization(client: TestClient) -> None:
    res = client.post(
        "/api/auth/register",
        json={
            "username": "  Amma_One  ",
            "display_name": "Amma",
            "password": "my quiet passphrase for ruko",
            "role": "elder",
            "preferred_locale": "te-IN",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["username"] == "amma_one"
    assert data["role"] == "elder"
    assert data["preferred_locale"] == "te-IN"
    assert "password_hash" not in data

    # Duplicate normalized username rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "username": "amma_one",
            "display_name": "Amma 2",
            "password": "another valid passphrase 123",
            "role": "guardian",
            "preferred_locale": "en-IN",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "USERNAME_UNAVAILABLE"


def test_registration_rejects_invalid_role_locale_and_short_password(
    client: TestClient,
) -> None:
    bad_role = client.post(
        "/api/auth/register",
        json={
            "username": "bad_role_user",
            "display_name": "Bad",
            "password": "valid long passphrase 123",
            "role": "admin",
        },
    )
    assert bad_role.status_code == 422

    bad_locale = client.post(
        "/api/auth/register",
        json={
            "username": "bad_loc_user",
            "display_name": "Bad",
            "password": "valid long passphrase 123",
            "role": "elder",
            "preferred_locale": "fr-FR",
        },
    )
    assert bad_locale.status_code == 422

    short_pw = client.post(
        "/api/auth/register",
        json={
            "username": "short_pw_user",
            "display_name": "Short",
            "password": "too short",
            "role": "elder",
        },
    )
    assert short_pw.status_code == 422


def test_argon2id_hash_and_opaque_session_cookie(client: TestClient) -> None:
    pw = "elderly safety passphrase 2026"
    client.post(
        "/api/auth/register",
        json={
            "username": "argon_check",
            "display_name": "Argon",
            "password": pw,
            "role": "elder",
        },
    )
    with get_session_factory()() as db:
        user = db.query(User).filter(User.username == "argon_check").one()
        assert user.password_hash.startswith("$argon2id$")
        assert pw not in user.password_hash

    login = client.post(
        "/api/auth/login",
        json={"username": "argon_check", "password": pw},
    )
    assert login.status_code == 200
    body = login.json()
    assert "token" not in body
    cookie_header = login.headers.get("set-cookie", "")
    assert "ruko_session=" in cookie_header
    assert "HttpOnly" in cookie_header
    assert "SameSite=lax" in cookie_header.lower() or "samesite=lax" in cookie_header.lower()

    raw_cookie = login.cookies.get("ruko_session")
    assert raw_cookie is not None
    with get_session_factory()() as db:
        session = (
            db.query(AuthSession)
            .filter(AuthSession.token_hash == hash_token(raw_cookie))
            .one_or_none()
        )
        assert session is not None
        assert session.token_hash != raw_cookie


def test_login_failures_and_throttling(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={
            "username": "throttle_user",
            "display_name": "Throttle",
            "password": "valid passphrase for throttle",
            "role": "elder",
        },
    )
    bad_pw = client.post(
        "/api/auth/login",
        json={"username": "throttle_user", "password": "wrong password value"},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["error"]["code"] == "INVALID_CREDENTIALS"

    missing = client.post(
        "/api/auth/login",
        json={"username": "no_such_user_xyz", "password": "wrong password value"},
    )
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # Trigger per-user throttling (limit is 10 per 300s)
    for _ in range(9):
        client.post(
            "/api/auth/login",
            json={"username": "throttle_user", "password": "wrong password value"},
        )
    limited = client.post(
        "/api/auth/login",
        json={"username": "throttle_user", "password": "wrong password value"},
    )
    assert limited.status_code == 429
    assert "retry-after" in limited.headers


def test_session_expiration_idle_logout_and_disabled_account(
    client: TestClient,
) -> None:
    with TestClient(client.app) as c:  # type: ignore[arg-type]
        _user, csrf = _register_and_login(c, "sess_lifecycle_user")
        me = c.get("/api/auth/me")
        assert me.status_code == 200

        raw_cookie = c.cookies.get("ruko_session")
        assert raw_cookie is not None

        # Logout revokes session immediately even if cookie is replayed
        logout = c.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
        assert logout.status_code == 200
        replay = c.get("/api/auth/me", cookies={"ruko_session": raw_cookie})
        assert replay.status_code == 401

        # Re-login and simulate idle timeout + absolute expiration + disabled user
        c.post(
            "/api/auth/login",
            json={
                "username": "sess_lifecycle_user",
                "password": "calm voice defence 2026",
            },
        )
        new_cookie = c.cookies.get("ruko_session")
        assert new_cookie is not None
        with get_session_factory()() as db:
            sess = (
                db.query(AuthSession).filter(AuthSession.token_hash == hash_token(new_cookie)).one()
            )
            sess.last_seen_at = utcnow() - timedelta(hours=30)
            db.commit()

        idle_res = c.get("/api/auth/me")
        assert idle_res.status_code == 401
        assert idle_res.json()["error"]["code"] == "SESSION_EXPIRED"

        # Fresh login, then disable user
        c.post(
            "/api/auth/login",
            json={
                "username": "sess_lifecycle_user",
                "password": "calm voice defence 2026",
            },
        )
        with get_session_factory()() as db:
            u = db.query(User).filter(User.username == "sess_lifecycle_user").one()
            u.is_active = False
            db.commit()
        disabled_res = c.get("/api/auth/me")
        assert disabled_res.status_code == 401


def test_profile_update_rejects_role_mass_assignment_and_logout_all(
    client: TestClient,
) -> None:
    with TestClient(client.app) as c1, TestClient(client.app) as c2:  # type: ignore[arg-type]
        _register_and_login(c1, "profile_user_1")
        c2.post(
            "/api/auth/register",
            json={
                "username": "profile_user_1",
                "display_name": "Unused",
                "password": "x",
                "role": "elder",
            },
        )
        c2.post(
            "/api/auth/login",
            json={"username": "profile_user_1", "password": "calm voice defence 2026"},
        )
        csrf1 = c1.get("/api/auth/csrf").json()["csrf_token"]

        # Mass assignment attempt
        bad_patch = c1.patch(
            "/api/users/me",
            json={"role": "guardian"},
            headers={"X-CSRF-Token": csrf1},
        )
        assert bad_patch.status_code == 422

        # Valid update
        ok_patch = c1.patch(
            "/api/users/me",
            json={"display_name": "Amma Updated", "preferred_locale": "hi-IN"},
            headers={"X-CSRF-Token": csrf1},
        )
        assert ok_patch.status_code == 200
        assert ok_patch.json()["display_name"] == "Amma Updated"
        assert ok_patch.json()["preferred_locale"] == "hi-IN"

        # Logout all revokes c2's session as well
        logout_all = c1.post("/api/auth/logout-all", headers={"X-CSRF-Token": csrf1})
        assert logout_all.status_code == 200
        assert c2.get("/api/auth/me").status_code == 401
