# RUKO — Guardian Pairing Workflow (Module 02)

## Design Goal

Guardian pairing must be **resistant to coercion and accidental access**. Simply entering a pairing code never grants immediate access to an elder's account or sessions.

## Two-Stage Pairing Lifecycle

1. **Invite Generation (Elder):**
   - Elder calls `POST /api/guardians/invites` on `/protect/family`.
   - Server generates a high-entropy single-use code (`RUKO-XXXX-XXXX`), stores only its HMAC-SHA256 hash (`code_hash`), and sets a 10-minute expiry (`RUKO_PAIRING_CODE_TTL_MINUTES=10`).
   - Elder may revoke any active invite immediately (`DELETE /api/guardians/invites/{invite_id}`).

2. **Code Redemption (Guardian):**
   - Guardian enters the code on `/guardian/connect` (`POST /api/guardians/pair`).
   - Server atomically claims the invite (preventing concurrent double-claims) and creates a `guardian_links` record with `status='pending'`.
   - At this stage, the guardian has **zero access** to the elder's sessions or status.

3. **Explicit Approval & Scoped Permissions (Elder):**
   - Elder reviews the pending request on `/protect/family` and chooses **Approve** (`POST /api/guardians/links/{link_id}/approve`) or **Reject** (`POST /api/guardians/links/{link_id}/reject`).
   - Elder can toggle individual permission scopes (`can_view_status`, `can_receive_alerts`, `can_join_live_session`, `can_view_incident_summary`) at any time via `PATCH /api/guardians/links/{link_id}/permissions`.

4. **Immediate Revocation (Elder or Guardian):**
   - Either party can disconnect immediately via `DELETE /api/guardians/links/{link_id}`, which sets `status='revoked'` and marks any active session participation by that guardian as left.
