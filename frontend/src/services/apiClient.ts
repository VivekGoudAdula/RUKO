/**
 * RUKO Frontend — Centralized typed API client.
 *
 * All backend communication goes through this module.
 * No feature or component should call fetch() directly.
 *
 * Design principles:
 *  - Same-origin /api URLs by default (no hardcoded localhost)
 *  - Typed error handling via ApiResult
 *  - Request cancellation via AbortController
 *  - Configurable timeout
 *  - Request ID support
 *  - Graceful handling of non-JSON and network errors
 */

import { API_BASE_URL, DEFAULT_REQUEST_TIMEOUT_MS } from '@/config/appConfig';
import type { ApiErrorResponse, ApiResult } from '@/types/api';

interface RequestOptions {
  /** AbortSignal for cancellation. Merged with internal timeout signal. */
  signal?: AbortSignal | undefined;
  /** Request timeout in ms. Defaults to DEFAULT_REQUEST_TIMEOUT_MS. */
  timeoutMs?: number | undefined;
  /** Additional headers. */
  headers?: Record<string, string> | undefined;
}

/**
 * Perform a typed GET request to the RUKO API.
 *
 * @param path   - API path relative to API_BASE_URL (e.g. '/health')
 * @param options - Optional abort signal, timeout and headers
 * @returns ApiResult<T> — discriminated union of success or error
 */
export async function apiGet<T>(
  path: string,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  const { signal, timeoutMs = DEFAULT_REQUEST_TIMEOUT_MS, headers = {} } = options;

  // Combine caller-supplied signal with an internal timeout signal.
  const timeoutController = new AbortController();
  const timeoutId = setTimeout(() => { timeoutController.abort(); }, timeoutMs);

  const combinedSignal = signal
    ? AbortSignal.any([signal, timeoutController.signal])
    : timeoutController.signal;

  const url = `${API_BASE_URL}${path}`;

  try {
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...headers,
      },
      signal: combinedSignal,
    });

    clearTimeout(timeoutId);

    // Try to parse JSON regardless of status code.
    let body: unknown;
    const contentType = response.headers.get('content-type') ?? '';
    if (contentType.includes('application/json')) {
      try {
        body = await response.json() as unknown;
      } catch {
        return {
          ok: false,
          error: 'Server returned invalid JSON.',
          status: response.status,
        };
      }
    } else {
      return {
        ok: false,
        error: `Unexpected content type: ${contentType}`,
        status: response.status,
      };
    }

    if (!response.ok) {
      // Try to extract a structured error message.
      const errBody = body as Partial<ApiErrorResponse>;
      const message = errBody.error?.message ?? `HTTP ${String(response.status)}`;
      return { ok: false, error: message, status: response.status };
    }

    return { ok: true, data: body as T };
  } catch (err: unknown) {
    clearTimeout(timeoutId);

    if (err instanceof DOMException && err.name === 'AbortError') {
      return { ok: false, error: 'Request timed out or was cancelled.' };
    }

    const message = err instanceof Error ? err.message : 'Network error.';
    return { ok: false, error: message };
  }
}
