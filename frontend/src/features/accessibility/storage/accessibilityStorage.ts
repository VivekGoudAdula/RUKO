import {
  DEFAULT_ACCESSIBILITY_PREFERENCES,
  type AccessibilityPreferences,
  type TextSizeOption,
} from '../types/accessibility';

const STORAGE_KEY = 'ruko.accessibility.preferences.v1';

const VALID_TEXT_SIZES = new Set<TextSizeOption>(['standard', 'large', 'extra-large']);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/**
 * Safely read and validate accessibility preferences from localStorage.
 * Recovers gracefully from unavailable storage or corrupted JSON.
 */
export function loadAccessibilityPreferences(): AccessibilityPreferences {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return DEFAULT_ACCESSIBILITY_PREFERENCES;
    }

    const parsed: unknown = JSON.parse(raw);
    if (!isRecord(parsed)) {
      return DEFAULT_ACCESSIBILITY_PREFERENCES;
    }

    const textSize =
      typeof parsed['textSize'] === 'string' &&
      VALID_TEXT_SIZES.has(parsed['textSize'] as TextSizeOption)
        ? (parsed['textSize'] as TextSizeOption)
        : DEFAULT_ACCESSIBILITY_PREFERENCES.textSize;

    return {
      textSize,
      enhancedContrast:
        typeof parsed['enhancedContrast'] === 'boolean'
          ? parsed['enhancedContrast']
          : DEFAULT_ACCESSIBILITY_PREFERENCES.enhancedContrast,
      reducedMotion:
        typeof parsed['reducedMotion'] === 'boolean'
          ? parsed['reducedMotion']
          : DEFAULT_ACCESSIBILITY_PREFERENCES.reducedMotion,
      elderControls:
        typeof parsed['elderControls'] === 'boolean'
          ? parsed['elderControls']
          : DEFAULT_ACCESSIBILITY_PREFERENCES.elderControls,
    };
  } catch {
    return DEFAULT_ACCESSIBILITY_PREFERENCES;
  }
}

/**
 * Safely persist accessibility preferences to localStorage.
 */
export function saveAccessibilityPreferences(prefs: AccessibilityPreferences): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore storage quota or private-browsing errors cleanly.
  }
}

/**
 * Remove stored accessibility preferences.
 */
export function clearAccessibilityPreferences(): void {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore unavailable storage.
  }
}
