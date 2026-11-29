"""Focused integration tests for Module 09 — Ruko Rescue."""

from __future__ import annotations

import io
import uuid

from app.rescue.evidence_collector import evidence_collector
from app.rescue.redaction import redact_sensitive_text
from app.sense.events import RiskEvent, sense_events
from app.sense.schemas import (
    RiskAssessment,
    RiskLevel,
    SignalCategory,
    SignalEvidence,
    SignalStrength,
)
from fastapi.testclient import TestClient
from pypdf import PdfReader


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


def test_redaction_preserves_amounts_and_masks_secrets() -> None:
    raw = (
        "The caller asked for OTP 482913, UPI PIN 9012, password MySecretPass99, "
        "and demanded 50000 rupees from +919876543210."
    )
    redacted = redact_sensitive_text(raw)
    assert "482913" not in redacted
    assert "9012" not in redacted
    assert "MySecretPass99" not in redacted
    assert "9876543210" not in redacted
    assert "50000 rupees" in redacted
    assert "[OTP REDACTED]" in redacted


def test_rescue_incident_redaction_review_pdf_export_auth_and_purge(client: TestClient) -> None:
    elder = TestClient(client.app)
    stranger = TestClient(client.app)

    e_hdrs = _register_and_login(elder, "rs_elder", "elder", "Rescue Elder")
    _register_and_login(stranger, "rs_stranger", "elder", "Stranger")

    for scope in ("protection_monitoring", "incident_evidence_retention"):
        elder.patch(
            f"/api/consents/{scope}",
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

    evidence_collector.start()
    try:
        assessment = RiskAssessment(
            assessment_id=str(uuid.uuid4()),
            protection_session_id=ps_id,
            call_id=None,
            risk_score=88,
            risk_level=RiskLevel.HIGH,
            suspected_category="bank_otp_impersonation",
            signals=[SignalCategory.CREDENTIAL_REQUEST, SignalCategory.MONEY_DEMAND],
            evidence=[
                SignalEvidence(
                    signal=SignalCategory.CREDENTIAL_REQUEST,
                    matched_text="Share your OTP 482913 and UPI PIN 9012 immediately.",
                    segment_id="seg-rs-1",
                    speaker="mixed",
                    language="en",
                    start_ms=0,
                    end_ms=3000,
                    strength=SignalStrength.STRONG,
                )
            ],
            analysis_quality="usable",
            speaker_attribution="mixed",
            recommended_action="avoid_action_and_verify",
            explanation="High-risk credential and money demand detected.",
            explanation_codes=["risk_high"],
            dedup_key="high:credential_request|money_demand:bank_otp_impersonation",
        )
        sense_events.publish(
            RiskEvent(event_type="risk.escalated", assessment=assessment, authorized=True)
        )

        # Create incident from session events.
        inc_res = elder.post(
            "/api/incidents",
            json={"protection_session_id": ps_id, "source_mode": "speakerphone"},
            headers=e_hdrs,
        )
        assert inc_res.status_code == 201, inc_res.text
        inc_id = inc_res.json()["id"]
        assert inc_res.json()["report"]["confirmed_loss_amount"] == "Unknown"

        # Evidence is already server-redacted.
        ev_res = elder.get(f"/api/incidents/{inc_id}/evidence")
        assert ev_res.status_code == 200
        assert len(ev_res.json()) == 1
        assert "482913" not in ev_res.json()[0]["redacted_content"]
        assert "9012" not in ev_res.json()[0]["redacted_content"]

        # Edit description with sensitive OTP/password -> server redacts & invalidates review.
        patch_res = elder.patch(
            f"/api/incidents/{inc_id}",
            json={
                "caller_claimed_identity": "Fake Bank Manager",
                "money_requested": "yes",
                "user_description": "Caller demanded 50000 rupees and password MySecretPass99.",
            },
            headers=e_hdrs,
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["report"]["review_status"] == "draft"
        assert "MySecretPass99" not in patch_res.json()["report"]["user_description"]

        # Regenerate & confirm review.
        elder.post(f"/api/incidents/{inc_id}/generate", headers=e_hdrs)
        rev_res = elder.post(
            f"/api/incidents/{inc_id}/review",
            json={"confirmed": True},
            headers=e_hdrs,
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["report"]["review_status"] == "reviewed"

        # Export genuine PDF and verify decoded PDF text via pypdf contains no test secrets.
        pdf_res = elder.get(f"/api/incidents/{inc_id}/report.pdf")
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert "no-store" in pdf_res.headers.get("cache-control", "")
        assert pdf_res.content.startswith(b"%PDF-")

        reader = PdfReader(io.BytesIO(pdf_res.content))
        extracted_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "Suspected Cyber Fraud Incident" in extracted_text
        assert "Unknown" in extracted_text
        assert "482913" not in extracted_text
        assert "9012" not in extracted_text
        assert "MySecretPass99" not in extracted_text

        # UTF-8 evidence attachment preserves full redacted text.
        txt_res = elder.get(f"/api/incidents/{inc_id}/evidence.txt")
        assert txt_res.status_code == 200
        assert "text/plain" in txt_res.headers["content-type"]
        assert "482913" not in txt_res.text

        # Unrelated user cannot view or export report.
        assert stranger.get(f"/api/incidents/{inc_id}").status_code == 403
        assert stranger.get(f"/api/incidents/{inc_id}/report.pdf").status_code == 403

        # Revoking incident_evidence_retention purges evidence.
        elder.patch(
            "/api/consents/incident_evidence_retention",
            json={"granted": False, "policy_version": "prototype-v1"},
            headers=e_hdrs,
        )
        assert elder.get(f"/api/incidents/{inc_id}/evidence").json() == []

        # Delete incident cleanly.
        del_res = elder.delete(f"/api/incidents/{inc_id}", headers=e_hdrs)
        assert del_res.status_code == 200
        assert elder.get(f"/api/incidents/{inc_id}").status_code == 404
    finally:
        evidence_collector.stop()
