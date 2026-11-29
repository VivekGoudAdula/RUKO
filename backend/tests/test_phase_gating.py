"""Focused tests for centralized Phase 2 / Phase 3 feature gating."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register_and_login_elder(client: TestClient, username: str) -> dict[str, str]:
    password = "ruko-elder-passphrase-2026"
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": "Test Elder",
            "password": password,
            "role": "elder",
            "preferred_locale": "en-IN",
        },
    )
    assert reg.status_code in (201, 409)
    login = client.post("/api/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    return {"X-CSRF-Token": csrf}


def test_phase_2_is_default_in_capabilities(client: TestClient) -> None:
    data = client.get("/api/capabilities").json()
    assert data["product_phase"] == 2
    assert data["features"]["phase3_enabled"] is False
    assert data["features"]["speakerphone_monitoring"] is True
    assert data["features"]["guardian_pairing"] is False
    assert data["features"]["ai_caller_takeover"] is False

    caps = {c["id"]: c for c in data["capabilities"]}
    assert caps["guardian_pairing"]["status"] == "disabled"
    assert caps["guardian_alerts"]["status"] == "disabled"
    assert caps["ai_call_takeover"]["status"] == "disabled"
    assert caps["incident_reporting"]["status"] == "available"


def test_phase_2_blocks_guardian_registration_and_phase3_routes(client: TestClient) -> None:
    reg_guardian = client.post(
        "/api/auth/register",
        json={
            "username": "phase2_guardian_blocked",
            "display_name": "Blocked Guardian",
            "password": "ruko-guardian-passphrase-2026",
            "role": "guardian",
            "preferred_locale": "en-IN",
        },
    )
    assert reg_guardian.status_code == 503
    assert reg_guardian.json()["error"]["code"] == "CAPABILITY_UNAVAILABLE"

    headers = _register_and_login_elder(client, "phase2_elder_core")

    # Core Phase 2 workflow works without family pairing
    consent_res = client.patch(
        "/api/consents/protection_monitoring",
        json={"granted": True},
        headers=headers,
    )
    assert consent_res.status_code == 200

    session_res = client.post(
        "/api/sessions",
        json={"preferred_locale": "en-IN", "monitoring_requested": True},
        headers=headers,
    )
    assert session_res.status_code == 201
    session_id = session_res.json()["id"]

    # Phase 3 endpoints are gated
    assert client.post("/api/guardians/invites", headers=headers).status_code == 503
    assert client.get("/api/guardian/alerts").status_code == 503
    assert (
        client.post(
            f"/api/sessions/{session_id}/request-family-support", headers=headers
        ).status_code
        == 503
    )
    assert client.get("/api/takeover/status").status_code == 503


def test_phase_2_engines_do_not_execute_when_disabled(client: TestClient) -> None:
    from app.database.session import get_session_factory
    from app.guardian.alert_service import create_guardian_alert
    from app.takeover.engine import takeover_engine
    from app.takeover.schemas import TakeoverScope

    with get_session_factory()() as db:
        alert = create_guardian_alert(
            db,
            elder_id="nonexistent",
            protection_session_id="nonexistent",
            call_id=None,
            source_assessment_id=None,
            source_intervention_id=None,
            trigger_type="risk_escalation",
            severity="high",
            suspected_category="urgency",
            safe_summary="test",
            signal_codes=[],
            explanation_codes=[],
            dedup_key="test",
        )
        assert alert is None

    snapshot, err = takeover_engine.authorize_takeover(
        user_id="nonexistent",
        user_role="elder",
        call_id="nonexistent",
        scope=TakeoverScope.SPEAK_ONLY,
        locale="en-IN",
    )
    assert snapshot is None
    assert err is not None and "Round 3" in err


def test_switching_to_phase_3_restores_capabilities_and_routes(
    client: TestClient,
    monkeypatch,
) -> None:
    headers = _register_and_login_elder(client, "phase3_elder_toggle")
    monkeypatch.setenv("RUKO_PRODUCT_PHASE", "3")

    data = client.get("/api/capabilities").json()
    assert data["product_phase"] == 3
    assert data["features"]["phase3_enabled"] is True
    caps = {c["id"]: c for c in data["capabilities"]}
    assert caps["guardian_pairing"]["status"] == "available"
    assert caps["guardian_alerts"]["status"] == "available"
    assert caps["ai_call_takeover"]["status"] == "available"

    assert client.get("/api/takeover/status").status_code == 200
    assert client.post("/api/guardians/invites", headers=headers).status_code == 201
