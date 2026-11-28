# RUKO — Authentication Architecture (Module 02)

## Overview

RUKO uses server-verified, opaque session authentication backed by **HttpOnly cookies** and **Argon2id** passphrase hashing. No bearer tokens, JWTs, or session identifiers are ever stored in `localStorage` or `sessionStorage`.

## Password & Passphrase Policy

- Minimum length: **15 characters** (`RUKO_PASSWORD_MIN_LENGTH`, bounded 12–128).
- Maximum length: **128 characters** (prevents hashing DoS).
- Hashing algorithm: **Argon2id** via `argon2-cffi` (`time_cost=3`, `memory_cost=65536` KiB, `parallelism=2` in runtime; reduced memory cost only in automated tests).
- Timing-safe verification: login performs a dummy Argon2id verification when the username does not exist so response timing does not leak account existence.

## Session Cookies & Lifecycle

- Cookie name: `ruko_session`
- Flags:
  - `HttpOnly=True`
  - `SameSite=Lax`
  - `Path=/`
  - `Secure=True` when `RUKO_MODE=production` (enforced by startup config validation) or `RUKO_COOKIE_SECURE=true`.
- Storage: only the **SHA-256 hash** of the 32-byte random opaque token is stored in `auth_sessions.token_hash`. Raw session tokens are never persisted.
- Lifetimes:
  - Absolute TTL: `RUKO_SESSION_TTL_HOURS` (default `168` hours / 7 days).
  - Idle timeout: `RUKO_SESSION_IDLE_TIMEOUT_MINUTES` (default `60` minutes), updated on active authenticated requests.
- Endpoints:
  - `POST /api/auth/register` — registers an `elder` or `guardian` account (`preferred_locale` validated against the 5 supported locales).
  - `POST /api/auth/login` — verifies credentials, issues `ruko_session` cookie.
  - `GET /api/auth/me` — returns the authenticated `UserPublic` profile or `401 AUTHENTICATION_REQUIRED`.
  - `GET /api/auth/csrf` — returns a session-bound HMAC-SHA256 CSRF token (held in frontend memory only).
  - `POST /api/auth/logout` — revokes the current session and clears the cookie.
  - `POST /api/auth/logout-all` — revokes all active sessions for the user across all devices.

## CSRF & Origin Protection

- Every state-changing authenticated request (`POST`, `PATCH`, `PUT`, `DELETE`) requires a valid `X-CSRF-Token` header bound to the current session ID via HMAC-SHA256 using the installation key.
- `Origin` / `Referer` same-origin checks run on cookie-setting (`login`, `register`) and mutating routes when an `Origin` header is present.
