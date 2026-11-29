"""Focused integration tests for Module 06 — Ruko Interrupt."""

from __future__ import annotations

import uuid

from app.interrupt.config import FRONTEND_WARNING_AUDIO_DIR, SUPPORTED_WARNING_LOCALES
from app.interrupt.engine import interrupt_engine
from app.interrupt.events import InterruptEvent, interrupt_events
from app.interrupt.message_library import list_warning_audio_coverage
from app.interrupt.schemas import InterventionClientEvent, InterventionState
from app.sense.events import RiskEvent, sense_events
from app.sense.schemas import RiskAssessment, RiskLevel, SignalCategory
from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, username: str, locale: str = "te-IN") -> dict[str, str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "password": "StrongPassword!123",
            "display_name": "Interrupt Elder",
            "role": "elder",
            "preferred_locale": locale,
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


def test_bundled_warning_audio_assets_exist_and_nonempty() -> None:
    coverage = list_warning_audio_coverage()
    assert set(SUPPORTED_WARNING_LOCALES).issubset(coverage.keys())
    for required in (
        "general_caution",
        "digital_arrest_warning",
        "credential_warning",
        "money_transfer_warning",
    ):
        assert required in coverage["en-IN"]
        path = FRONTEND_WARNING_AUDIO_DIR / "en-IN" / f"{required}.mp3"
        assert path.exists() and path.stat().st_size > 1000


def test_sense_event_triggers_localized_interrupt_dedup_and_stop_cancellation(
    client: TestClient,
) -> None:
    elder = TestClient(client.app)
    hdrs = _register_and_login(elder, "interrupt_elder_1", locale="te-IN")
    elder.patch(
        "/api/consents/protection_monitoring",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers=hdrs,
    )
    ps = elder.post(
        "/api/sessions",
        json={"preferred_locale": "te-IN", "monitoring_requested": True},
        headers=hdrs,
    ).json()
    ps_id = ps["id"]
    elder.post(f"/api/sessions/{ps_id}/ready", headers=hdrs)

    received: list[InterruptEvent] = []
    unsub = interrupt_events.subscribe(received.append)
    interrupt_engine.start()

    try:
        assessment = RiskAssessment(
            assessment_id=str(uuid.uuid4()),
            protection_session_id=ps_id,
            call_id=None,
            risk_score=85,
            risk_level=RiskLevel.HIGH,
            suspected_category="digital_arrest",
            signals=[SignalCategory.ARREST_THREAT, SignalCategory.MONEY_DEMAND],
            analysis_quality="usable",
            speaker_attribution="caller",
            recommended_action="avoid_action_and_verify",
            explanation="Multiple coercive signals detected.",
            explanation_codes=["risk_high", "combo_digital_arrest_extortion"],
            dedup_key="high:arrest_threat|money_demand:digital_arrest",
            preferred_warning_language="te-IN",
        )
        sense_events.publish(
            RiskEvent(event_type="risk.escalated", assessment=assessment, authorized=True)
        )

        requested = [e for e in received if e.event_type == "intervention.requested"]
        assert len(requested) == 1
        req_payload = requested[0].payload
        assert req_payload["locale"] == "te-IN"
        assert req_payload["message_id"] == "digital_arrest_warning"
        assert req_payload["audio_url"] in (
            "/audio/warnings/te-IN/digital_arrest_warning.mp3",
            None,
        )

        # Duplicate risk event within cooldown must NOT trigger a second warning.
        sense_events.publish(
            RiskEvent(event_type="risk.updated", assessment=assessment, authorized=True)
        )
        requested_after_dup = [e for e in received if e.event_type == "intervention.requested"]
        assert len(requested_after_dup) == 1

        # Acknowledgement updates state without clearing high-risk protection context.
        interrupt_engine.handle_client_event(
            ps_id,
            InterventionClientEvent(
                type="intervention.acknowledged",
                intervention_id=req_payload["intervention_id"],
            ),
        )
        snap = interrupt_engine.get_snapshot(ps_id)
        assert snap.state == InterventionState.INTERVENTION_ACKNOWLEDGED

        # Consent revocation cancels active warning and suppresses stale risk events.
        elder.patch(
            "/api/consents/protection_monitoring",
            json={"granted": False, "policy_version": "prototype-v1"},
            headers=hdrs,
        )
        cancelled = [e for e in received if e.event_type == "intervention.cancelled"]
        assert len(cancelled) >= 1

        sense_events.publish(
            RiskEvent(event_type="risk.escalated", assessment=assessment, authorized=True)
        )
        assert len([e for e in received if e.event_type == "intervention.requested"]) == 1
    finally:
        unsub()
        interrupt_engine.clear_session(ps_id, cancel_active=False)
