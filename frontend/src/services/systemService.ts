/**
 * RUKO Frontend — System service.
 *
 * Typed functions for health and capability endpoints.
 * All calls use the centralized apiClient — no direct fetch() here.
 */

import { apiGet } from './apiClient';
import type {
  ApiResult,
  CapabilitiesResponse,
  HealthResponse,
} from '@/types/api';

/**
 * Fetch the backend health status.
 * This call must not trigger external requests on the server.
 */
export async function getHealth(
  signal?: AbortSignal,
): Promise<ApiResult<HealthResponse>> {
  return apiGet<HealthResponse>('/health', signal ? { signal } : {});
}

/**
 * Fetch the current capability registry.
 * Returns which RUKO features are implemented, available, or planned.
 */
export async function getCapabilities(
  signal?: AbortSignal,
): Promise<ApiResult<CapabilitiesResponse>> {
  return apiGet<CapabilitiesResponse>('/capabilities', signal ? { signal } : {});
}
