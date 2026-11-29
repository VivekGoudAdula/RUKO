/**
 * RUKO Frontend — Shared API type contracts.
 *
 * These types mirror the backend Pydantic schemas.
 * Keep them in sync with backend/app/domains/ and backend/app/schemas/.
 */

export type ErrorCode =
  | 'VALIDATION_ERROR'
  | 'NOT_FOUND'
  | 'BAD_REQUEST'
  | 'UNAUTHORIZED'
  | 'FORBIDDEN'
  | 'CAPABILITY_UNAVAILABLE'
  | 'INTERNAL_ERROR'
  | 'AUTHENTICATION_REQUIRED'
  | 'INVALID_CREDENTIALS'
  | 'SESSION_EXPIRED'
  | 'CSRF_VALIDATION_FAILED'
  | 'USERNAME_UNAVAILABLE'
  | 'PAIRING_CODE_INVALID'
  | 'PAIRING_CODE_EXPIRED'
  | 'PAIRING_CODE_REVOKED'
  | 'PAIRING_RATE_LIMITED'
  | 'GUARDIAN_LINK_NOT_ACTIVE'
  | 'PERMISSION_REQUIRED'
  | 'CONSENT_REQUIRED'
  | 'CONTACT_ALREADY_EXISTS'
  | 'INVALID_SESSION_TRANSITION'
  | 'RATE_LIMITED';

export interface ApiErrorDetail {
  code: ErrorCode;
  message: string;
  details: string[];
  request_id: string | null;
}

export interface ApiErrorResponse {
  error: ApiErrorDetail;
}

// ---------------------------------------------------------------------------
// System types
// ---------------------------------------------------------------------------

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  mode: string;
  timestamp: string;
}

export type CapabilityStatus =
  | 'available'
  | 'disabled'
  | 'unavailable'
  | 'not_configured'
  | 'not_implemented'
  | 'initializing'
  | 'degraded';

export interface CapabilityInfo {
  id: string;
  name: string;
  status: CapabilityStatus;
  required: boolean;
  reason: string | null;
}

export interface CapabilitiesResponse {
  version: string;
  mode: string;
  product_phase?: number;
  features?: Record<string, boolean | number>;
  capabilities: CapabilityInfo[];
}

// ---------------------------------------------------------------------------
// Identity & Authentication (Module 02)
// ---------------------------------------------------------------------------

export type UserRole = 'elder' | 'guardian';

export interface UserPublic {
  id: string;
  username: string;
  display_name: string;
  role: UserRole;
  preferred_locale: string;
  is_active: boolean;
  created_at: string;
}

export interface CsrfResponse {
  csrf_token: string;
}

export interface LogoutResponse {
  logged_out: boolean;
}

// ---------------------------------------------------------------------------
// Guardian Pairing & Links (Module 02)
// ---------------------------------------------------------------------------

export type InviteStatus = 'active' | 'claimed' | 'revoked' | 'expired';

export interface PairingInvite {
  invite_id: string;
  code: string;
  status: InviteStatus;
  expires_at: string;
  created_at: string;
}

export type GuardianLinkStatus = 'pending' | 'active' | 'rejected' | 'revoked';

export type GuardianPermission =
  | 'receive_risk_alerts'
  | 'view_session_status'
  | 'view_incident_summary'
  | 'acknowledge_alerts'
  | 'request_safety_check';

export interface GuardianLink {
  id: string;
  elder_id: string;
  elder_username: string;
  elder_display_name: string;
  guardian_id: string;
  guardian_username: string;
  guardian_display_name: string;
  status: GuardianLinkStatus;
  permissions: GuardianPermission[];
  requested_at: string;
  approved_at: string | null;
  revoked_at: string | null;
}

// ---------------------------------------------------------------------------
// Trusted Contacts (Module 02)
// ---------------------------------------------------------------------------

export interface TrustedContact {
  id: string;
  display_name: string;
  relationship: string;
  phone_last_four: string;
  masked_phone: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// ---------------------------------------------------------------------------
// Consent (Module 02)
// ---------------------------------------------------------------------------

export type ConsentScope =
  | 'protection_monitoring'
  | 'guardian_risk_alerts'
  | 'guardian_incident_summary'
  | 'incident_evidence_retention';

export interface ConsentState {
  scope: ConsentScope;
  granted: boolean;
  policy_version: string;
  updated_at: string | null;
}

export interface ConsentHistoryItem {
  id: string;
  scope: ConsentScope;
  granted: boolean;
  policy_version: string;
  recorded_at: string;
}

// ---------------------------------------------------------------------------
// Protection Sessions (Module 02)
// ---------------------------------------------------------------------------

export type ProtectionSessionStatus = 'created' | 'ready' | 'ended' | 'cancelled';

export interface ProtectionParticipant {
  id: string;
  user_id: string;
  display_name: string;
  participant_role: string;
  joined_at: string;
  left_at: string | null;
}

export interface ProtectionSession {
  id: string;
  owner_id: string;
  owner_display_name: string;
  status: ProtectionSessionStatus;
  preferred_locale: string;
  monitoring_requested: boolean;
  created_at: string;
  started_at: string | null;
  ended_at: string | null;
  participants: ProtectionParticipant[];
}

// ---------------------------------------------------------------------------
// API client result types
// ---------------------------------------------------------------------------

export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: string; code?: ErrorCode | undefined; status?: number | undefined };
