# RUKO Takeover (Module 08) — Controlled WebRTC Voice Takeover

## 1. Explicit Authorization & State Machine
- Takeover never activates automatically on high-risk detection; the elder must explicitly authorize `"Let Ruko speak for you"` on an active protected WebRTC call via `POST /api/takeover/calls/{call_id}/authorize`.
- Two distinct scopes: `speak_only` (returns control to elder) and `speak_and_end_call` (automatically ends the controlled WebRTC call after disengagement).
- Guardians and callers are strictly rejected (`403 Forbidden`). Authorization is call-scoped and expires after 30s (`MAX_TAKEOVER_DURATION_SECONDS`) or upon cancellation/revocation.

## 2. Outgoing WebRTC Track Replacement
- `frontend/src/features/takeover/services/outgoingAudioService.ts` captures the original `RTCRtpSender.track` and its mute state (`previousMicEnabled`), disables the microphone (`orig.enabled = false`), creates an `AudioContext` + `MediaStreamAudioDestinationNode`, and calls `await sender.replaceTrack(syntheticTrack)`.
- Predefined MP3 responses are decoded (`decodeAudioData`) and played via `AudioBufferSourceNode` into `destination` so the remote WebRTC peer receives Ruko's audio directly.
- On cancellation or completion, `restoreOriginalTrack()` restores `originalTrack` and preserves `previousMicEnabled` (never unmuting a previously muted microphone).

## 3. Restricted Dialogue Policy & Bundled Audio
- `dialogue_policy.py` treats caller transcripts (`webrtc_remote` only) as untrusted input and maps detected coercion signals to 9 fixed intents in `resources/responses.json` across `en-IN`, `hi-IN`, `te-IN`, `ta-IN`, and `bn-IN`.
- Bounded to `1` disclosure + at most `2` contextual refusals + `1` termination notice within `30s`.
- **Bundled Audio:** 45 MP3 files (`9` intents × `5` locales) under `frontend/public/audio/takeover/` generated with `edge-tts` (`en-IN-NeerjaNeural`, `hi-IN-SwaraNeural`, `te-IN-ShrutiNeural`, `ta-IN-PallaviNeural`, `bn-IN-TanishaaNeural`). *Licensing note:* Generated via Microsoft Edge Read Aloud neural voices for hackathon prototype demonstration; native-recorded or commercially licensed voice assets should be used before public redistribution.

## 4. WebRTC-Only Limitation & Module 09 Contract
- Native cellular-call audio replacement is not possible from a browser; `/protect/listen` displays explicit speakerphone-only guidance.
- `takeover_events.subscribe(callback)` emits `takeover.authorized`, `takeover.started`, `takeover.response_completed`, `takeover.restored`, `takeover.completed`, `takeover.cancelled`, `takeover.failed`, and `takeover.disengage_requested` for Module 09 incident reporting.
