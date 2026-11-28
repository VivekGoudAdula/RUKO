"""Focused Module 04 tests: audio WS authorization, real Faster-Whisper STT & latency."""

from __future__ import annotations

import subprocess
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


def _register_and_login(
    client: TestClient, username: str, role: str, display_name: str
) -> dict[str, str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": display_name,
            "password": "mango river lotus bridge",
            "role": role,
            "preferred_locale": "en-IN",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"username": username, "password": "mango river lotus bridge"},
    )
    assert login.status_code == 200
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    return {"X-CSRF-Token": csrf}


def _generate_spoken_wav_pcm16(text: str) -> bytes | None:
    """Synthesize a real spoken 16kHz mono PCM16 WAV via Windows SpeechSynthesizer."""
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "speech.wav"
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, 16, 1); "
            f"$s.SetOutputToWaveFile('{wav_path}', $fmt); "
            f"$s.Speak('{text}'); "
            "$s.Dispose()"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            timeout=15,
            check=False,
        )
        if res.returncode != 0 or not wav_path.exists():
            return None
        with wave.open(str(wav_path), "rb") as wf:
            return wf.readframes(wf.getnframes())


def test_audio_ws_rejects_unauth_missing_consent_and_non_owner(client: TestClient) -> None:
    unauth_client = TestClient(client.app)
    try:
        with unauth_client.websocket_connect("/ws/audio/nonexistent"):
            raise AssertionError("Unauthenticated audio WS must be rejected")
    except WebSocketDisconnect as exc:
        assert exc.code == 4401

    elder = TestClient(client.app)
    guardian = TestClient(client.app)
    elder_hdrs = _register_and_login(elder, "voice_elder_1", "elder", "Voice Elder")
    _register_and_login(guardian, "voice_guard_1", "guardian", "Voice Guard")

    ps = elder.post(
        "/api/sessions",
        json={"preferred_locale": "en-IN", "monitoring_requested": False},
        headers=elder_hdrs,
    ).json()
    ps_id = ps["id"]

    # Without monitoring consent, audio.start is rejected.
    with elder.websocket_connect(f"/ws/audio/{ps_id}") as ws:
        ws.send_json(
            {
                "type": "audio.start",
                "source": "ambient_microphone",
                "sample_rate": 16000,
                "channels": 1,
                "encoding": "pcm_s16le",
                "language": "en",
            }
        )
        err = ws.receive_json()
        assert err["type"] == "audio.error"

    # Non-owner guardian cannot stream audio even if elder grants consent.
    elder.patch(
        "/api/consents/protection_monitoring",
        json={"granted": True, "policy_version": "prototype-v1"},
        headers=elder_hdrs,
    )
    with guardian.websocket_connect(f"/ws/audio/{ps_id}") as g_ws:
        g_ws.send_json(
            {
                "type": "audio.start",
                "source": "ambient_microphone",
                "sample_rate": 16000,
                "channels": 1,
                "encoding": "pcm_s16le",
                "language": "en",
            }
        )
        err = g_ws.receive_json()
        assert err["type"] == "audio.error"


def test_real_faster_whisper_stt_and_audio_stream_stop(client: TestClient) -> None:
    from app.voice.model_manager import model_manager
    from app.voice.transcription import transcribe_audio_chunk

    pcm_bytes = _generate_spoken_wav_pcm16(
        "This is an urgent call from the bank. Please share your OTP now."
    )
    assert pcm_bytes is not None and len(pcm_bytes) > 3200

    # Ensure shared Faster-Whisper model loads synchronously for this focused check.
    model_manager.start_background_load()
    deadline = time.monotonic() + 120.0
    while model_manager.readiness().status == "initializing" and time.monotonic() < deadline:
        time.sleep(0.5)

    readiness = model_manager.readiness()
    assert readiness.status == "ready", f"Model failed to load: {readiness.error}"

    samples = np.frombuffer(pcm_bytes, dtype="<i2").astype(np.float32) / 32768.0
    t0 = time.monotonic()
    result = transcribe_audio_chunk(samples, language="en", captured_monotonic=t0)
    assert result is not None
    assert len(result.text) > 5
    print(
        f"\n[STT MEASURED] text={result.text!r} lang={result.language} "
        f"inference_ms={result.inference_ms} total_latency_ms={result.total_latency_ms}"
    )

    # Also verify authorized /ws/audio/{id} accepts frames, emits transcript, and stops cleanly.
    elder = TestClient(client.app)
    hdrs = _register_and_login(elder, "voice_elder_2", "elder", "Voice Elder 2")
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

    with elder.websocket_connect(f"/ws/audio/{ps_id}") as ws:
        ws.send_json(
            {
                "type": "audio.start",
                "source": "ambient_microphone",
                "sample_rate": 16000,
                "channels": 1,
                "encoding": "pcm_s16le",
                "language": "en",
            }
        )
        ready = ws.receive_json()
        assert ready["type"] == "audio.ready"

        # Stream 100ms (3200-byte) frames + 600ms trailing silence to trigger VAD endpoint.
        frame_bytes = 3200
        for off in range(0, len(pcm_bytes), frame_bytes):
            ws.send_bytes(pcm_bytes[off : off + frame_bytes])
        silence = b"\x00" * (frame_bytes * 7)
        for off in range(0, len(silence), frame_bytes):
            ws.send_bytes(silence[off : off + frame_bytes])

        ws.send_json({"type": "audio.stop", "reason": "graceful_complete"})

        got_transcript = False
        for _ in range(100):
            try:
                msg = ws.receive_json()
            except WebSocketDisconnect:
                break
            if msg.get("type") == "transcript.segment":
                got_transcript = True
                assert msg["payload"]["protection_session_id"] == ps_id
                assert len(msg["payload"]["text"]) > 3
                break
        assert got_transcript, "Expected transcript.segment from authorized audio stream"
