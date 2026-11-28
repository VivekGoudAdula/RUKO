# RUKO — Communication & WebRTC Architecture (Module 03)

## Overview

Module 03 establishes browser-to-browser WebRTC audio calling over an authenticated FastAPI WebSocket signaling channel (`/ws/communication`). It operates in a controlled browser calling environment and does **not** intercept native cellular calls.

## Call Lifecycle (`CallStatus`)

`ringing` → `connecting` → `connected` ↔ `reconnecting` → `ended` | `failed`  
Before acceptance: `ringing` → `declined` | `cancelled` | `missed` (ring timeout: `RUKO_CALL_RING_TIMEOUT_SECONDS=45`).

Call states are stored in `calls` (`0002_module_03_calls`) separately from `protection_sessions`. Raw audio, raw SDP/ICE payloads, and plaintext caller phone numbers are **never** persisted or logged.

## WebSocket & REST Contracts

- **WebSocket:** `GET /ws/communication`
  - Authenticates via the `HttpOnly` `ruko_session` cookie and validates `Origin` before `accept()`.
  - Bounded message size (`RUKO_WS_MAX_MESSAGE_BYTES=65536`), validated `WsEnvelope` (`type`, `request_id`, `call_id`, `payload`).
  - Events: `connection.ping`/`connection.pong`, `call.incoming`, `call.accept`, `call.accepted`, `call.reject`, `call.cancel`, `call.offer`, `call.answer`, `call.ice_candidate`, `call.connected`, `call.protection_changed`, `call.end`, `call.ended`, `call.error`.
  - Single-process prototype limitation: `ConnectionManager` is in-memory; multi-worker deployments require Redis or another pub/sub broker.
- **REST:**
  - `GET /api/calls/ice-config` (authenticated only — never exposes permanent TURN credentials to unauthenticated callers)
  - `POST /api/calls` (authenticated + CSRF + rate-limited)
  - `GET /api/calls`, `GET /api/calls/{call_id}` (participant-isolated)

## WebRTC, STUN/TURN & Local Calling

- Native `RTCPeerConnection` + `navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }, video: false })`.
- Deterministic initiator: caller creates the SDP offer after `call.accepted`; recipient creates the SDP answer. Incoming ICE candidates are buffered until `remoteDescription` is set.
- **HTTPS / Localhost requirement:** Browsers require a secure context (`https://` or `http://localhost` / `http://127.0.0.1`) for `getUserMedia()` microphone capture.
- **STUN/TURN limitation:** Default STUN (`stun:stun.l.google.com:19302`) works on same-machine and standard networks; restrictive symmetric NATs or corporate firewalls require configuring `RUKO_TURN_URL`, `RUKO_TURN_USERNAME`, and `RUKO_TURN_CREDENTIAL`.

## Protection-Session & Future Module Boundaries

- **Answer with RUKO:** Checks `protection_monitoring` consent (`CONSENT_REQUIRED` if off, prompting the elder without auto-granting), creates/associates a `ProtectionSession`, and enables `protection_requested`. Only the recipient/elder can toggle protection mid-call.
- **Module 04 interface (`CommunicationStreamBoundary` in `CallContext`):** Exposes separate `localStream`, `remoteStream`, `callId`, `protectionSessionId`, `protectionEnabled`, and `mediaConnectionState` without mixing speaker audio.
- **Module 08 interface:** `getAudioSender()` exposes the outgoing `RTCRtpSender` so authorized AI takeover can replace the outgoing audio track in Module 08.
