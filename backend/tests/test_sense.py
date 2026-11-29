"""Focused verification tests for Module 05 — Ruko Sense."""

from __future__ import annotations

import time
import uuid

from app.sense.authorization import session_lifecycle
from app.sense.classifier.predictor import classifier_predictor
from app.sense.classifier.training import load_jsonl_dataset
from app.sense.config import DATA_DIR
from app.sense.engine import sense_engine
from app.sense.events import RiskEvent, sense_events
from app.sense.schemas import RiskLevel
from app.sense.temporal.memory import temporal_memory
from app.voice.schemas import AudioSourceType, TranscriptSegment
from app.voice.transcript_store import transcript_store
from fastapi.testclient import TestClient


def _register_and_login(
    client: TestClient, username: str, role: str, display_name: str
) -> dict[str, str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "password": "StrongPassword!123",
            "display_name": display_name,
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


def test_classifier_loaded_and_holdout_examples_with_fp_safeguards() -> None:
    assert classifier_predictor.ensure_loaded(), "Trained local classifier artifact must load."

    holdout = load_jsonl_dataset(DATA_DIR / "holdout.jsonl")
    assert len(holdout) >= 15

    # Run focused holdout subset (EN, HI, TE suspicious + genuine + ambiguous) and print actual outputs.
    sample_ids = {
        "ho_001",  # EN digital arrest scam
        "ho_004",  # HI digital arrest scam
        "ho_006",  # TE digital arrest scam
        "ho_011",  # EN genuine safety advice mentioning OTP + digital arrest
        "ho_012",  # EN genuine awareness mentioning police + digital arrest
        "ho_014",  # HI genuine bank safety + family verification
        "ho_015",  # TE genuine awareness mentioning OTP + digital arrest
        "ho_018",  # EN ambiguous bank voicemail
    }
    results = {}
    for row in holdout:
        if row["id"] not in sample_ids:
            continue
        assessment = sense_engine.analyze_stateless(
            text=row["text"],
            language=row["language"],
            speaker="caller",
        )
        results[row["id"]] = assessment
        print(
            f"\n[HOLDOUT {row['id']} | {row['language']} | true={row['label']}] "
            f"score={assessment.risk_score} level={assessment.risk_level.value} "
            f"cat={assessment.suspected_category} signals={[s.value for s in assessment.signals]} "
            f"clf={assessment.classifier_support.predicted_label if assessment.classifier_support else 'none'} "
            f"latency_ms={assessment.processing_latency_ms}"
        )

    assert results["ho_001"].risk_level == RiskLevel.HIGH
    assert results["ho_004"].risk_level in (RiskLevel.ELEVATED, RiskLevel.HIGH)
    assert results["ho_006"].risk_level in (RiskLevel.ELEVATED, RiskLevel.HIGH)

    # Genuine conversations with OTP / police / bank / digital arrest must NOT trigger HIGH risk.
    assert results["ho_011"].risk_level != RiskLevel.HIGH
    assert results["ho_012"].risk_level != RiskLevel.HIGH
    assert results["ho_014"].risk_level != RiskLevel.HIGH
    assert results["ho_015"].risk_level != RiskLevel.HIGH
    assert results["ho_018"].risk_level == RiskLevel.UNCERTAIN


def test_temporal_progression_transcript_dispatch_and_privacy_suppression(
    client: TestClient,
) -> None:
    elder = TestClient(client.app)
    hdrs = _register_and_login(elder, "sense_elder_1", "elder", "Sense Elder")
    elder.patch(
        "/api/consents/protection_monitoring",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers=hdrs,
    )
    ps = elder.post(
        "/api/sessions",
        json={"preferred_locale": "en-IN", "monitoring_requested": True},
        headers=hdrs,
    ).json()
    ps_id = ps["id"]
    elder.post(f"/api/sessions/{ps_id}/ready", headers=hdrs)

    received_events: list[RiskEvent] = []
    unsub = sense_events.subscribe(received_events.append)
    sense_engine.start()

    try:
        # Step 1-4: Consecutive transcript segments escalate from LOW/ELEVATED to HIGH.
        utterances = [
            "Hello, I am calling from CBI cyber crime department.",
            "A digital arrest warrant is issued against your Aadhaar.",
            "Do not tell your family or hang up the call.",
            "Transfer 50000 rupees immediately to the verification account.",
        ]
        for idx, text in enumerate(utterances):
            seg = TranscriptSegment(
                segment_id=f"seg-{idx}-{uuid.uuid4()}",
                protection_session_id=ps_id,
                call_id=None,
                source=AudioSourceType.AMBIENT_MICROPHONE,
                speaker="mixed",
                text=text,
                language="en",
                start_ms=idx * 3000,
                end_ms=(idx + 1) * 3000,
                quality="usable",
                processing_latency_ms=120,
            )
            transcript_store.append(seg)

        # Wait briefly for bounded Sense worker to process all 4 segments.
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            latest = temporal_memory.get_latest(ps_id)
            if latest and latest.risk_level == RiskLevel.HIGH:
                break
            time.sleep(0.05)

        latest = temporal_memory.get_latest(ps_id)
        assert latest is not None
        assert latest.risk_level == RiskLevel.HIGH
        assert latest.risk_score >= 70
        assert any(ev.assessment.protection_session_id == ps_id for ev in received_events)

        # API endpoint returns session-authorized risk.
        res = elder.get(f"/api/sense/sessions/{ps_id}/risk")
        assert res.status_code == 200
        assert res.json()["risk_level"] == "high"

        # Consent revocation must clear memory and suppress stale in-flight results.
        stale_gen = session_lifecycle.current_generation(ps_id)
        elder.patch(
            "/api/consents/protection_monitoring",
            json={"granted": False, "policy_version": "prototype-v1"},
            headers=hdrs,
        )
        assert temporal_memory.get_latest(ps_id) is None

        stale_seg = TranscriptSegment(
            segment_id=f"stale-{uuid.uuid4()}",
            protection_session_id=ps_id,
            call_id=None,
            source=AudioSourceType.AMBIENT_MICROPHONE,
            speaker="mixed",
            text="Tell me your OTP right now!",
            language="en",
            start_ms=15000,
            end_ms=18000,
            quality="usable",
            processing_latency_ms=50,
        )
        out = sense_engine.process_segment(stale_seg, expected_generation=stale_gen)
        assert out is None
        assert temporal_memory.get_latest(ps_id) is None
    finally:
        unsub()
        sense_engine.clear_session_state(ps_id)
