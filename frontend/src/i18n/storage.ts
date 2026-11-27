import { DEFAULT_LOCALE, isSupportedLocale } from './languageRegistry';
import type { SupportedLocale } from './types';

const LOCALE_STORAGE_KEY = 'ruko.ui.locale.v1';

/**
 * Load saved UI locale from localStorage, falling back to en-IN.
 */
export function loadStoredLocale(): SupportedLocale {
  try {
    const raw = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    if (isSupportedLocale(raw)) {
      return raw;
    }
    return DEFAULT_LOCALE;
  } catch {
    return DEFAULT_LOCALE;
  }
}

/**
 * Persist UI locale selection to localStorage.
 */
export function saveStoredLocale(locale: SupportedLocale): void {
  try {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  } catch {
    // Ignore storage failures in restricted environments.
  }
}
