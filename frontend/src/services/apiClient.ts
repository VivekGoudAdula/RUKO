/**
 * RUKO Frontend — Centralized typed API client.
 *
 * All backend communication goes through this module.
 * Handles same-origin /api URLs, HttpOnly session cookies (credentials: 'include'),
 * in-memory CSRF token management, request cancellation, and typed ApiResult responses.
 */

import { API_BASE_URL, DEFAULT_REQUEST_TIMEOUT_MS } from '@/config/appConfig';
import type { ApiErrorResponse, ApiResult, CsrfResponse } from '@/types/api';

interface RequestOptions {
  /** AbortSignal for cancellation. Merged with internal timeout signal. */
  signal?: AbortSignal | undefined;
  /** Request timeout in ms. Defaults to DEFAULT_REQUEST_TIMEOUT_MS. */
  timeoutMs?: number | undefined;
  /** Additional headers. */
  headers?: Record<string, string> | undefined;
  /** Skip CSRF token injection (e.g. login/register before session exists). */
  skipCsrf?: boolean | undefined;
}

const MUTATING_METHODS = new Set(['POST', 'PATCH', 'PUT', 'DELETE']);

/** In-memory CSRF token only — never persisted in browser storage. */
let csrfToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;

/** Register a callback invoked when the backend returns HTTP 401. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

/** Clear the in-memory CSRF token (e.g. on logout). */
export function clearCsrfToken(): void {
  csrfToken = null;
}

async function fetchCsrfToken(signal?: AbortSignal): Promise<string | null> {
  const result = await apiRequest<CsrfResponse>('GET', '/auth/csrf', undefined, {
    signal,
    skipCsrf: true,
  });
  if (result.ok) {
    csrfToken = result.data.csrf_token;
    return csrfToken;
  }
  return null;
}

/** Refresh the in-memory CSRF token from the backend. */
export async function refreshCsrfToken(): Promise<string | null> {
  csrfToken = null;
  return fetchCsrfToken();
}

async function apiRequest<T>(
  method: string,
  path: string,
  bodyPayload?: unknown,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  const {
    signal,
    timeoutMs = DEFAULT_REQUEST_TIMEOUT_MS,
    headers = {},
    skipCsrf = false,
  } = options;

  const requestHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    ...headers,
  };

  if (MUTATING_METHODS.has(method) && !skipCsrf) {
    const token = csrfToken ?? (await fetchCsrfToken(signal));
    if (token) {
      requestHeaders['X-CSRF-Token'] = token;
    }
  }

  const timeoutController = new AbortController();
  const timeoutId = setTimeout(() => {
    timeoutController.abort();
  }, timeoutMs);

  const onCallerAbort = (): void => {
    timeoutController.abort();
  };
  if (signal) {
    if (signal.aborted) {
      timeoutController.abort();
    } else {
      signal.addEventListener('abort', onCallerAbort, { once: true });
    }
  }
  const combinedSignal = timeoutController.signal;

  const url = `${API_BASE_URL}${path}`;

  try {
    const fetchInit: RequestInit = {
      method,
      credentials: 'include',
      headers: requestHeaders,
      signal: combinedSignal,
    };
    if (bodyPayload !== undefined) {
      fetchInit.body = JSON.stringify(bodyPayload);
    }

    const response = await fetch(url, fetchInit);

    clearTimeout(timeoutId);

    let body: unknown;
    const contentType = response.headers.get('content-type') ?? '';
    if (contentType.includes('application/json')) {
      try {
        body = (await response.json()) as unknown;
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
      const errBody = body as Partial<ApiErrorResponse>;
      const code = errBody.error?.code;
      const message = errBody.error?.message ?? `HTTP ${String(response.status)}`;
      if (response.status === 401) {
        csrfToken = null;
        if (path !== '/auth/me' && path !== '/auth/login' && unauthorizedHandler) {
          unauthorizedHandler();
        }
      }
      return { ok: false, error: message, code, status: response.status };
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

/** Perform a typed GET request to the RUKO API. */
export async function apiGet<T>(
  path: string,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  return apiRequest<T>('GET', path, undefined, options);
}

/** Perform a typed POST request to the RUKO API. */
export async function apiPost<T>(
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  return apiRequest<T>('POST', path, body, options);
}

/** Perform a typed PATCH request to the RUKO API. */
export async function apiPatch<T>(
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  return apiRequest<T>('PATCH', path, body, options);
}

/** Perform a typed DELETE request to the RUKO API. */
export async function apiDelete<T>(
  path: string,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  return apiRequest<T>('DELETE', path, undefined, options);
}
