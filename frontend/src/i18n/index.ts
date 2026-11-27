import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import {
  DEFAULT_LOCALE,
  isSupportedLocale,
  TRANSLATION_NAMESPACES,
} from './languageRegistry';
import { loadStoredLocale, saveStoredLocale } from './storage';
import type { SupportedLocale } from './types';

import enCommon from './locales/en-IN/common.json';
import enNavigation from './locales/en-IN/navigation.json';
import enLanding from './locales/en-IN/landing.json';
import enSystem from './locales/en-IN/system.json';
import enAccessibility from './locales/en-IN/accessibility.json';

import hiCommon from './locales/hi-IN/common.json';
import hiNavigation from './locales/hi-IN/navigation.json';
import hiLanding from './locales/hi-IN/landing.json';
import hiSystem from './locales/hi-IN/system.json';
import hiAccessibility from './locales/hi-IN/accessibility.json';

import teCommon from './locales/te-IN/common.json';
import teNavigation from './locales/te-IN/navigation.json';
import teLanding from './locales/te-IN/landing.json';
import teSystem from './locales/te-IN/system.json';
import teAccessibility from './locales/te-IN/accessibility.json';

import taCommon from './locales/ta-IN/common.json';
import taNavigation from './locales/ta-IN/navigation.json';
import taLanding from './locales/ta-IN/landing.json';
import taSystem from './locales/ta-IN/system.json';
import taAccessibility from './locales/ta-IN/accessibility.json';

import bnCommon from './locales/bn-IN/common.json';
import bnNavigation from './locales/bn-IN/navigation.json';
import bnLanding from './locales/bn-IN/landing.json';
import bnSystem from './locales/bn-IN/system.json';
import bnAccessibility from './locales/bn-IN/accessibility.json';

export const resources = {
  'en-IN': {
    common: enCommon,
    navigation: enNavigation,
    landing: enLanding,
    system: enSystem,
    accessibility: enAccessibility,
  },
  'hi-IN': {
    common: hiCommon,
    navigation: hiNavigation,
    landing: hiLanding,
    system: hiSystem,
    accessibility: hiAccessibility,
  },
  'te-IN': {
    common: teCommon,
    navigation: teNavigation,
    landing: teLanding,
    system: teSystem,
    accessibility: teAccessibility,
  },
  'ta-IN': {
    common: taCommon,
    navigation: taNavigation,
    landing: taLanding,
    system: taSystem,
    accessibility: taAccessibility,
  },
  'bn-IN': {
    common: bnCommon,
    navigation: bnNavigation,
    landing: bnLanding,
    system: bnSystem,
    accessibility: bnAccessibility,
  },
} as const;

export function syncDocumentLanguage(locale: SupportedLocale): void {
  if (typeof document !== 'undefined') {
    document.documentElement.lang = locale;
  }
}

const initialLocale = loadStoredLocale();
syncDocumentLanguage(initialLocale);

void i18n.use(initReactI18next).init({
  resources,
  lng: initialLocale,
  fallbackLng: DEFAULT_LOCALE,
  defaultNS: 'common',
  ns: [...TRANSLATION_NAMESPACES],
  interpolation: {
    escapeValue: false,
  },
  returnNull: false,
  returnEmptyString: false,
});

/**
 * Change active UI language, persist preference, and update `<html lang>`.
 */
export async function changeAppLanguage(locale: string): Promise<SupportedLocale> {
  const target: SupportedLocale = isSupportedLocale(locale) ? locale : DEFAULT_LOCALE;
  await i18n.changeLanguage(target);
  saveStoredLocale(target);
  syncDocumentLanguage(target);
  return target;
}

export { i18n };
