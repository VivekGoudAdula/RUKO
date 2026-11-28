# RUKO Interrupt (Module 06) — Spoken Intervention Documentation

## 1. Deterministic State Machine
`backend/app/interrupt/state_machine.py` enforces session-isolated transitions across:
`inactive`, `monitoring`, `caution`, `high_risk`, `intervention_pending`, `intervention_playing`, `intervention_acknowledged`, `support_recommended`, `monitoring_unavailable`, `stopped`.
- Hysteresis preserves prior `high_risk` context across brief silences or single low-risk segments.
- Acknowledging a warning records `intervention_acknowledged` without marking the caller safe.

## 2. Policy & Localized Warning Library
- `backend/app/interrupt/policy.py` maps Sense `risk_level`, `signals`, and `suspected_category` to fixed, reviewed messages in `backend/app/interrupt/resources/warnings.json` (`en-IN`, `hi-IN`, `te-IN`, `ta-IN`, `bn-IN`).
- Spoken warning language follows the elder's explicit preference (`preferred_warning_language` / control selector) rather than switching to the caller's detected language.
- *Translation note:* Safety-critical regional translations should undergo native-speaker review before real-world production deployment.

## 3. Bundled Audio Assets & Speech Fallback
- **Primary:** 40 static MP3 files (`8` core warnings × `5` locales) under `frontend/public/audio/warnings/{en-IN,hi-IN,te-IN,ta-IN,bn-IN}/`, generated via `edge-tts` (`en-IN-NeerjaNeural`, `hi-IN-SwaraNeural`, `te-IN-ShrutiNeural`, `ta-IN-PallaviNeural`, `bn-IN-TanishaaNeural`).
- **Secondary:** Browser `window.speechSynthesis` (`speechService.ts`) with `voiceschanged` handling and local voice preference.
- **Final Fallback:** Visual-only localized safety card + explicit `unavailable` / `blocked` status + "Enable spoken warnings" recovery button.

## 4. Deduplication, Feedback-Loop Prevention & Privacy Cleanup
- `scheduler.py` enforces `dedup_key` + `message_id` deduplication, `30s` elevated cooldown, `15s` persistent high-risk repeat cooldown, and `8` automatic warnings/session cap.
- **WebRTC Mode A:** Warnings play locally; remote `<audio>` volume ducks to `0.2` during playback and restores to `1.0` afterward.
- **Speakerphone Mode B:** `useVoiceMonitor` pauses ambient-microphone PCM submission (`audio.pause` + `400ms` post-playback echo tail) during warning playback so RUKO does not re-transcribe its own warnings. In speakerphone mode, warnings may be audible to the cellular caller.
- **Consent/Stop:** `user_stop`, consent revocation, and session end/cancel immediately bump session generation, cancel active warnings (`intervention.cancelled`), and suppress stale events.

## 5. Module 07 & 08 Integration Contracts
- Internal subscriber `interrupt_events.subscribe(callback)` delivers `InterruptEvent(event_type, protection_session_id, payload, authorized)` for `intervention.requested`, `intervention.playing`, `intervention.completed`, `intervention.acknowledged`, `intervention.cancelled`, `intervention.failed`, and `intervention.support_recommended` without exposing private transcripts.
