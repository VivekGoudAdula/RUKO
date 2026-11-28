# RUKO Guardian (Module 07) — Real-Time Family Intervention Documentation

## 1. Alert Triggers & Authorization
`backend/app/guardian/engine.py` subscribes to `sense_events` and `interrupt_events`:
- Automatically creates alerts on `RiskLevel.HIGH` (with signals) and `intervention.support_recommended`, or on explicit elder `"Contact my family"` requests (`POST /api/sessions/{session_id}/request-family-support`).
- Revalidates active `ProtectionSession`, `guardian_risk_alerts` consent, active `GuardianLink`, and `receive_risk_alerts` / `acknowledge_alerts` / `request_safety_check` / `view_incident_summary` permissions on every delivery, fetch, reconnect, and acknowledgement.
- Never includes raw audio, private transcripts, OTPs, or phone numbers in alert payloads.

## 2. Delivery Semantics, Offline Handling & Escalation
- `guardian_alert_deliveries` tracks per-guardian states: `pending`, `sent`, `delivered`, `acknowledged`, `expired`, `cancelled`, `failed`.
- `/ws/guardian` delivers alerts to connected guardian tabs (`sent`), receives `guardian.alert.received` receipts (`delivered`), and delivers non-expired pending alerts upon reconnect.
- If the primary guardian does not acknowledge within 30 seconds, `alert_service.py` escalates to the next authorized guardian.
- **Limitations:** Connected web sessions are the notification channel in this prototype (no SMS, push notifications, or automatic police dispatch).

## 3. Safety Confirmation & Data Retention
- `safety_checks` tracks `not_requested`, `requested`, `elder_responded_safe`, `elder_responded_need_help`, `elder_responded_unsure`, `expired`, `cancelled`.
- Only the elder can submit `/api/safety-checks/{check_id}/respond`. Acknowledging or responding does not mark an incident resolved.
- Consent or link revocation cancels active deliveries (`cancel_active_alerts_for_elder`) and revokes subsequent access.

## 4. Module 08 & 09 Integration Boundaries
- `guardian_events.subscribe(callback)` publishes `GuardianEvent` (`guardian.alert.created`, `guardian.alert.received`, `guardian.alert.acknowledged`, `guardian.contact.requested`, `guardian.safety_check.responded`) for Module 08 (Takeover) and Module 09 (Rescue).
