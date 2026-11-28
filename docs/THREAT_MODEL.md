# RUKO — Threat Model (Module 02)

## Scope

Covers identity, session management, guardian pairing, trusted contacts, consent, and protection session authorization introduced in Module 02.

## Key Threats & Mitigations

| Threat | Mitigation |
| --- | --- |
| **Token theft via XSS** | `ruko_session` stored exclusively in `HttpOnly`, `SameSite=Lax` cookie; no tokens in `localStorage`/`sessionStorage`. |
| **Cross-Site Request Forgery (CSRF)** | Session-bound HMAC-SHA256 `X-CSRF-Token` required on all mutating routes + `Origin`/`Referer` validation. |
| **Brute-force login / pairing code guessing** | In-memory rate limiting on `/api/auth/login`, `/api/auth/register`, and `/api/guardians/pair`; pairing invites auto-revoke after `RUKO_PAIRING_MAX_ATTEMPTS` (5) failed attempts. |
| **Race condition on single-use pairing code** | Atomic SQLite `UPDATE ... WHERE status='active' AND expires_at > now` inside transaction ensures at most one guardian can claim an invite. |
| **Coercive or unauthorized guardian access** | Two-stage pairing: redeeming a code creates only a `pending` link; the elder must explicitly approve and can revoke immediately at any time. |
| **Trusted contact PII exposure** | Full phone numbers are normalized to E.164 (`phonenumbers`) and stored only as keyed HMAC-SHA256 fingerprints plus `phone_last_four` (`••••••3210`). |
| **Caller-ID spoofing** | Explicit UI and documentation notice: phone fingerprint matching will never be used as sole proof of identity in future voice/call modules. |
| **Privilege escalation / mass assignment** | Strict Pydantic schemas forbid role changes on profile updates and derive actor identity solely from the verified session cookie. |
