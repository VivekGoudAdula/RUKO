# RUKO — Voice Processing & Transcription Architecture (Module 04)

## Supported Audio Sources

| Source (`AudioSourceType`) | Speaker Attribution | Mode |
| --- | --- | --- |
| `webrtc_remote` | `caller` | Mode A — Protected WebRTC call (`remoteStream`) |
| `webrtc_local` | `elder` | Mode A — Separately authorized local stream (`localStream`) |
| `ambient_microphone` | `mixed` | Mode B — Two-device speakerphone protection (`/protect/listen`) |

Ambient speakerphone capture requires **two devices**: Device A places/receives the cellular call on speakerphone; Device B runs RUKO nearby. Ordinary browsers cannot intercept native cellular audio on the same device.

## Audio Format & WebSocket Contract

- **Browser Capture:** `AudioWorklet` (`/worklets/pcm-capture-processor.js`) reads the actual `AudioContext.sampleRate`, mixes to mono, applies a 1-pole anti-aliasing low-pass filter, resamples statefully to `16000` Hz, and emits `100 ms` frames (`1600` samples / `3200` bytes signed little-endian `pcm_s16le`).
- **WebSocket:** `GET /ws/audio/{protection_session_id}`
  - Authenticates via `HttpOnly` `ruko_session` cookie + `Origin` validation.
  - Enforces protection-session ownership (`owner_id`), active `protection_monitoring` consent, and call/protection binding for WebRTC sources. Guardians cannot stream or retrieve private audio.
  - Initialization JSON: `{"type":"audio.start","source":"webrtc_remote","call_id":"...","sample_rate":16000,"channels":1,"encoding":"pcm_s16le","language":"auto"}`.
  - Control events: `audio.ready`, `audio.pause`, `audio.resume`, `audio.language`, `audio.stop`, `audio.backpressure`, `audio.error`, `voice.status`, `transcript.segment`.

## Model Lifecycle, VAD & Caching

- **VAD:** Faster-Whisper's bundled Silero ONNX VAD (`512`-sample / `32 ms` windows, `0.5` threshold, `300 ms` pre-roll, `250 ms` min speech, `500 ms` silence, `5.0 s` max chunk) with a clearly labelled `degraded_fixed_window` fallback if unavailable.
- **STT:** One shared CPU-only `WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4, num_workers=1)` initialized asynchronously in a background thread so the UI stays responsive.
- First setup downloads public Hugging Face model assets into `RUKO_STT_DOWNLOAD_ROOT` (no HF token required; no external cloud transcription).

## Language Support & Limitations

- Speech language selector (`auto`, `en`, `hi`, `te`, `ta`, `bn`) is independent from the UI locale.
- Uses `task="transcribe"` to preserve original spoken and code-switched Indian languages rather than translating to English.
- Model indicators (`avg_logprob`, `no_speech_prob`, `language_probability`) provide coarse quality labels (`usable`, `low_confidence`, `uncertain`), not calibrated accuracy percentages.

## Privacy & Module 05 Integration Contract

- Audio buffers and rolling transcripts (`RUKO_TRANSCRIPT_WINDOW_SECONDS=60`) live in memory only, are never logged or saved to disk, and are cleared on stop, consent revocation, or session end.
- **Module 05 Boundary:** `app.voice.transcript_store.transcript_store.subscribe(listener)` delivers finalized `TranscriptSegment` objects (`segment_id`, `protection_session_id`, `call_id`, `source`, `speaker`, `text`, `language`, `start_ms`, `end_ms`, `quality`, `is_final`, `processing_latency_ms`).
