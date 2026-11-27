/**
 * RUKO Frontend — Shared API type contracts.
 *
 * These types mirror the backend Pydantic schemas.
 * Keep them in sync with backend/app/schemas/.
 */

// ---------------------------------------------------------------------------
// Error contracts
// ---------------------------------------------------------------------------

export type ErrorCode =
  | 'VALIDATION_ERROR'
  | 'NOT_FOUND'
  | 'BAD_REQUEST'
  | 'UNAUTHORIZED'
  | 'FORBIDDEN'
  | 'CAPABILITY_UNAVAILABLE'
  | 'INTERNAL_ERROR';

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
  capabilities: CapabilityInfo[];
}

// ---------------------------------------------------------------------------
// API client result types
// ---------------------------------------------------------------------------

export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: string; status?: number };
