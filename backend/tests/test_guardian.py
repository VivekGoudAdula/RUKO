"""Focused integration tests for Module 07 — Ruko Guardian."""

from __future__ import annotations

import uuid

from app.guardian.engine import guardian_engine
from app.sense.events import RiskEvent, sense_events
from app.sense.schemas import RiskAssessment, RiskLevel, SignalCategory
from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, username: str, role: str, name: str) -> dict[str, str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "password": "StrongPassword!123",
            "display_name": name,
            "role": role,
            "preferred_locale": "en-IN",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = client.post(
        "/api/auth/login",
        json={"username": username, "password": "StrongPassword!123"},
    )
    assert login.status_code == 200, login.text
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    return {"X-CSRF-Token": csrf}


def test_guardian_alert_ws_delivery_ack_isolation_and_safety_check(client: TestClient) -> None:
    elder = TestClient(client.app)
    guardian = TestClient(client.app)
    stranger = TestClient(client.app)

    e_hdrs = _register_and_login(elder, "g7_elder", "elder", "Amma")
    g_hdrs = _register_and_login(guardian, "g7_guardian", "guardian", "Beta")
    s_hdrs = _register_and_login(stranger, "g7_stranger", "guardian", "Stranger")

    # Pair elder & guardian with all required permissions.
    inv = elder.post("/api/guardians/invites", headers=e_hdrs).json()
    pair = guardian.post("/api/guardians/pair", json={"code": inv["code"]}, headers=g_hdrs)
    assert pair.status_code in (200, 201), pair.text
    link_id = pair.json()["id"]
    elder.post(
        f"/api/guardians/links/{link_id}/approve",
        json={
            "permissions": [
                "receive_risk_alerts",
                "view_session_status",
                "view_incident_summary",
                "acknowledge_alerts",
                "request_safety_check",
            ]
        },
        headers=e_hdrs,
    )

    # Grant monitoring + guardian risk alert consents.
    elder.patch(
        "/api/consents/protection_monitoring",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers=e_hdrs,
    )
    elder.patch(
        "/api/consents/guardian_risk_alerts",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers=e_hdrs,
    )

    ps = elder.post(
        "/api/sessions",
        json={"preferred_locale": "en-IN", "monitoring_requested": True},
        headers=e_hdrs,
    ).json()
    ps_id = ps["id"]
    elder.post(f"/api/sessions/{ps_id}/ready", headers=e_hdrs)

    guardian_engine.start()

    # Connect guardian over /ws/guardian and emit a Sense HIGH-risk event.
    with guardian.websocket_connect("/ws/guardian") as g_ws:
        conn_msg = g_ws.receive_json()
        assert conn_msg["type"] == "guardian.connected"

        assessment = RiskAssessment(
            assessment_id=str(uuid.uuid4()),
            protection_session_id=ps_id,
            call_id=None,
            risk_score=88,
            risk_level=RiskLevel.HIGH,
            suspected_category="digital_arrest",
            signals=[
                SignalCategory.AUTHORITY_CLAIM,
                SignalCategory.SECRECY,
                SignalCategory.MONEY_DEMAND,
            ],
            analysis_quality="usable",
            speaker_attribution="caller",
            recommended_action="avoid_action_and_verify",
            explanation="Multiple coercive signals detected.",
            explanation_codes=["risk_high", "combo_digital_arrest_extortion"],
            dedup_key="high:authority_claim|money_demand|secrecy:digital_arrest",
            preferred_warning_language="en-IN",
        )
        sense_events.publish(
            RiskEvent(event_type="risk.escalated", assessment=assessment, authorized=True)
        )

        alert_msg = g_ws.receive_json()
        assert alert_msg["type"] == "guardian.alert.created"
        alert_id = alert_msg["payload"]["alert_id"]

        # Guardian client sends delivery receipt.
        g_ws.send_json({"type": "guardian.alert.received", "alert_id": alert_id})

    # Unrelated guardian cannot read or acknowledge the alert.
    assert stranger.get(f"/api/guardian/alerts/{alert_id}").status_code == 403
    assert (
        stranger.post(f"/api/guardian/alerts/{alert_id}/acknowledge", headers=s_hdrs).status_code
        == 403
    )

    # Authorized guardian acknowledges; elder family-status reflects acknowledgement.
    ack_res = guardian.post(f"/api/guardian/alerts/{alert_id}/acknowledge", headers=g_hdrs)
    assert ack_res.status_code == 200
    assert ack_res.json()["delivery_state"] == "acknowledged"

    fam_res = elder.get(f"/api/sessions/{ps_id}/family-status")
    assert fam_res.status_code == 200
    assert fam_res.json()["status"] == "alert_acknowledged"

    # Guardian requests safety check; guardian cannot respond on elder's behalf; elder responds safe.
    sc_res = guardian.post(f"/api/guardian/alerts/{alert_id}/safety-check", headers=g_hdrs)
    assert sc_res.status_code == 201 or sc_res.status_code == 200
    check_id = sc_res.json()["check_id"]

    assert (
        guardian.post(
            f"/api/safety-checks/{check_id}/respond",
            json={"response": "safe"},
            headers=g_hdrs,
        ).status_code
        == 403
    )
    resp_res = elder.post(
        f"/api/safety-checks/{check_id}/respond",
        json={"response": "safe"},
        headers=e_hdrs,
    )
    assert resp_res.status_code == 200
    assert resp_res.json()["state"] == "elder_responded_safe"
