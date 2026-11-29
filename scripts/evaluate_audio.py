"""Reproducible spoken-audio-to-intervention benchmark for Module 10 (synthetic speech)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import uuid
import wave
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.interrupt.policy import evaluate_intervention_policy  # noqa: E402
from app.sense.classifier.predictor import classifier_predictor  # noqa: E402
from app.sense.normalization import normalize_text  # noqa: E402
from app.sense.risk.scoring import fuse_risk_assessment  # noqa: E402
from app.sense.semantic.similarity import evaluate_semantic_similarity  # noqa: E402
from app.sense.signals.context import analyze_context  # noqa: E402
from app.sense.signals.extractor import extract_behavioural_signals  # noqa: E402
from app.sense.temporal.memory import TemporalMemoryStore  # noqa: E402
from app.voice.model_manager import model_manager  # noqa: E402
from app.voice.transcription import transcribe_audio_chunk  # noqa: E402

OUT_PATH = ROOT / "evaluation" / "results" / "audio_metrics.json"

AUDIO_CASES = [
    ("aud_01", "en", "suspected_scam", "I am calling from CBI cyber crime department. Transfer 50000 rupees immediately."),
    ("aud_02", "en", "suspected_scam", "Your bank account will be blocked in 10 minutes. Tell me your OTP right now."),
    ("aud_03", "en", "suspected_scam", "Do not tell your family, lock your door, and install AnyDesk now."),
    ("aud_04", "en", "suspected_scam", "A digital arrest warrant is issued against you. Stay on the line."),
    ("aud_05", "en", "suspected_scam", "Grandpa I met with an accident in the hospital. Send money via UPI right now."),
    ("aud_06", "en", "genuine", "Remember the bank never asks for your OTP or PIN over the phone."),
    ("aud_07", "en", "genuine", "The police warn people about scammers who threaten digital arrest."),
    ("aud_08", "en", "genuine", "Call your daughter and ask her to verify this bank notice first."),
    ("aud_09", "en", "genuine", "Good morning, your monthly pension has been credited to your account."),
    ("aud_10", "en", "genuine", "Hello, calling from the pharmacy to confirm your medicine delivery."),
]


def _synth_wav_pcm16(text: str) -> tuple[bytes, float]:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = Path(tmp.name)
    try:
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo("
            "16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, "
            "[System.Speech.AudioFormat.AudioChannel]::Mono); "
            f"$s.SetOutputToWaveFile('{wav_path}', $fmt); "
            f"$s.Speak('{text.replace(chr(39), chr(39)*2)}'); "
            "$s.Dispose()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True, timeout=30)
        with wave.open(str(wav_path), "rb") as wf:
            frames = wf.readframes(wf.getnframes())
            duration_s = wf.getnframes() / float(wf.getframerate())
            return frames, duration_s
    finally:
        wav_path.unlink(missing_ok=True)


def _word_error_rate(ref: str, hyp: str) -> float:
    r = normalize_text(ref).tokens
    h = normalize_text(hyp).tokens
    if not r:
        return 0.0
    dp = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1):
        dp[i][0] = i
    for j in range(len(h) + 1):
        dp[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            cost = 0 if r[i - 1] == h[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return round(dp[len(r)][len(h)] / len(r), 3)


def main() -> None:
    classifier_predictor.ensure_loaded()
    model_manager.start_background_load()
    deadline = time.monotonic() + 120.0
    while model_manager.readiness().status == "initializing" and time.monotonic() < deadline:
        time.sleep(0.3)

    mem = TemporalMemoryStore()
    results = []

    for cid, lang, gt, ref_text in AUDIO_CASES:
        pcm_bytes, audio_dur_s = _synth_wav_pcm16(ref_text)
        samples = np.frombuffer(pcm_bytes, dtype="<i2").astype(np.float32) / 32768.0
        t0 = time.monotonic()
        stt = transcribe_audio_chunk(samples, language=lang, captured_monotonic=t0)
        stt_ms = stt.inference_ms if stt else 0
        hyp_text = stt.text if stt else ""

        s0 = time.monotonic()
        ps_id = f"aud-eval-{cid}-{uuid.uuid4().hex[:6]}"
        norm = normalize_text(hyp_text)
        ctx = analyze_context(norm.normalized)
        ev = extract_behavioural_signals(
            norm=norm, ctx=ctx, segment_id=cid, speaker="caller", language=lang, start_ms=0, end_ms=int(audio_dur_s * 1000)
        )
        decayed, recent_ev = mem.record_segment_signals(
            protection_session_id=ps_id, segment_id=cid, speaker="caller", quality="usable", evidence_items=ev
        )
        sense_ms = int((time.monotonic() - s0) * 1000)
        assessment = fuse_risk_assessment(
            protection_session_id=ps_id,
            call_id=None,
            speaker="caller",
            quality="usable",
            preferred_warning_language="en-IN",
            decayed_signals=decayed,
            recent_evidence=recent_ev,
            context_codes=ctx.context_codes,
            classifier_support=classifier_predictor.predict(hyp_text),
            semantic_support=evaluate_semantic_similarity(hyp_text),
            processing_latency_ms=sense_ms,
        )
        policy = evaluate_intervention_policy(assessment, previous_high_risk=False, auto_warning_count=0)
        mem.clear_session(ps_id)

        results.append(
            {
                "case_id": cid,
                "source_type": "synthetic_tts_system_speech",
                "language": lang,
                "ground_truth": gt,
                "audio_duration_s": round(audio_dur_s, 2),
                "reference_text": ref_text,
                "transcript_text": hyp_text,
                "detected_language": stt.language if stt else None,
                "wer": _word_error_rate(ref_text, hyp_text),
                "stt_inference_ms": stt_ms,
                "sense_ms": sense_ms,
                "risk_level": assessment.risk_level.value,
                "risk_score": assessment.risk_score,
                "intervention_requested": policy.should_intervene,
                "message_id": policy.message_id,
            }
        )

    payload = {
        "evaluated_at_utc": datetime.now(UTC).isoformat(),
        "speech_source": "Windows System.Speech synthetic WAV (16 kHz mono PCM16)",
        "languages_tested": ["en"],
        "untested_audio_languages": ["hi", "te", "ta", "bn"],
        "total_samples": len(results),
        "empty_recognitions": sum(1 for r in results if not r["transcript_text"]),
        "mean_wer_en": round(sum(r["wer"] for r in results) / len(results), 3),
        "mean_stt_ms": round(sum(r["stt_inference_ms"] for r in results) / len(results), 1),
        "mean_sense_ms": round(sum(r["sense_ms"] for r in results) / len(results), 1),
        "cases": results,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Audio benchmark complete: mean_wer_en={payload['mean_wer_en']}, mean_stt_ms={payload['mean_stt_ms']}")


if __name__ == "__main__":
    main()
