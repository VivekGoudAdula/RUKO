# RUKO — Database & Migration Architecture (Module 02)

## Engine & Persistence

- **Database:** SQLite via SQLAlchemy 2.x (`backend/app/database/`) with `WAL` journal mode and `PRAGMA foreign_keys=ON` enabled on every connection.
- **Migrations:** Alembic (`backend/alembic/`) executed automatically on application startup (`run_migrations()` in `app/core/lifecycle.py`).
- **Docker Persistence:** `docker-compose.yml` mounts the named volume `ruko_data` at `/data`, storing `sqlite:////data/ruko.db` and the installation key `/data/ruko.key` across container restarts.

## Installation Key

- Managed by `backend/app/security/installation_keys.py`.
- A 32-byte random secret key is generated atomically with `0600` permissions on first startup if `RUKO_INSTALLATION_KEY_PATH` does not exist.
- Used for HMAC-SHA256 CSRF token binding, trusted-contact phone fingerprinting, and pairing code hashing.
- If the database already contains records referencing an existing key and the key file is missing, startup fails explicitly (`RuntimeError`) rather than silently invalidating stored fingerprints.

## Schema (`0001_initial_module_02_schema`)

1. `users` — accounts (`id`, `username_normalized`, `display_name`, `role`, `preferred_locale`, `password_hash`, `is_active`, timestamps).
2. `auth_sessions` — opaque session hashes (`token_hash`, `user_id`, `expires_at`, `last_seen_at`, `revoked_at`).
3. `pairing_invites` — single-use hashed pairing codes (`elder_id`, `code_hash`, `status`, `expires_at`, `failed_attempts`, `claimed_by_user_id`).
4. `guardian_links` — elder–guardian relationships (`elder_id`, `guardian_id`, `status`, four permission booleans, approval/revocation timestamps).
5. `trusted_contacts` — per-owner normalized contacts (`owner_user_id`, `display_name`, `relationship`, `phone_fingerprint`, `phone_last_four`, `is_active`).
6. `consent_records` — append-only consent ledger (`user_id`, `scope`, `granted`, `policy_version`, `recorded_at`).
7. `protection_sessions` — deterministic session records (`elder_id`, `status`, `preferred_locale`, `monitoring_requested`, lifecycle timestamps).
8. `protection_participants` — session participant join/leave records (`session_id`, `user_id`, `role`, `joined_at`, `left_at`).
9. `audit_events` — security & lifecycle audit trail (`event_type`, `actor_user_id`, `target_type`, `target_id`, `metadata_json`, `created_at`).
