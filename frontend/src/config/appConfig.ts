/**
 * RUKO Frontend — Application configuration constants.
 *
 * Keep all configuration separate from implementation.
 * Never hardcode localhost URLs in production code.
 * Vite's development proxy handles /api forwarding locally.
 */

/** Application version — must match backend VERSION in app/__init__.py */
export const APP_VERSION = '0.1.0';

/** Application display name */
export const APP_NAME = 'RUKO';

/** Application tagline */
export const APP_TAGLINE = 'Real-time Voice Defence for Bharat';

/**
 * API base URL.
 *
 * Uses relative paths so the same build works on any origin.
 * The Vite dev proxy forwards /api to localhost:8000.
 * Production uses same-origin serving — no hardcoded host.
 */
export const API_BASE_URL = '/api';

/** Default request timeout in milliseconds */
export const DEFAULT_REQUEST_TIMEOUT_MS = 10_000;

/** How long to wait before showing a loading indicator (ms) */
export const LOADING_DEBOUNCE_MS = 300;

/**
 * Enable developer component preview route (/ui-preview).
 * Active in development and hackathon local mode unless explicitly disabled.
 */
export const ENABLE_UI_PREVIEW =
  (import.meta.env['VITE_ENABLE_UI_PREVIEW'] as string | undefined) !== 'false';

/**
 * Active RUKO product release phase (2 = Core, 3 = Advanced).
 * Defaults to Phase 2 without requiring an .env file.
 */
function resolveInitialProductPhase(): 2 | 3 {
  const raw = import.meta.env['VITE_RUKO_PRODUCT_PHASE'] as string | undefined;
  return raw === '3' ? 3 : 2;
}

export const PRODUCT_PHASE: 2 | 3 = resolveInitialProductPhase();
