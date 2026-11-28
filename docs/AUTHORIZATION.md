# RUKO — Authorization & Access Control (Module 02)

## Core Principles

1. **Default-Deny Authorization:** Every protected route requires an authenticated, active user (`is_active=True`).
2. **Server-Derived Identity:** User IDs and roles are derived exclusively from the verified `ruko_session` cookie — never from request body fields or client headers.
3. **Explicit Role Separation:**
   - `elder`: owns protection sessions, pairing invites, guardian approvals/permissions, and trusted contacts.
   - `guardian`: can redeem pairing invites, view their own links, and access elder sessions/statuses only when an `active` `guardian_links` record grants the required permission scope.
4. **No Mass Assignment:** Public registration accepts `elder` or `guardian` only; `PATCH /api/users/me` updates only `display_name` and `preferred_locale`.

## Guardian Permission Scopes

Every `guardian_links` record carries four explicit boolean scopes:

| Scope | Effect |
| --- | --- |
| `can_view_status` | View the elder's protection sessions (`GET /api/sessions`, `GET /api/sessions/{id}`). |
| `can_receive_alerts` | Reserved for Module 07 risk alerts (also requires elder `guardian_risk_alerts` consent). |
| `can_join_live_session` | Join or leave an authorized protection session (`POST /api/sessions/{id}/join`, `leave`). |
| `can_view_incident_summary` | Reserved for Module 09 incident summaries (also requires elder `guardian_incident_summary` consent). |

## Cross-Account Isolation

- Non-owners without an `active` guardian link receive `403 FORBIDDEN` or `404` on another user's resources.
- Revoking a guardian link (`DELETE /api/guardians/links/{link_id}`) immediately revokes access and removes active guardian participation from open protection sessions.
- Consent checks (`protection_monitoring`) are enforced server-side before creating a protection session with `monitoring_requested=True`.
