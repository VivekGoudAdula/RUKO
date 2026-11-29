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
import enAuth from './locales/en-IN/auth.json';
import enProfile from './locales/en-IN/profile.json';
import enFamily from './locales/en-IN/family.json';
import enContacts from './locales/en-IN/contacts.json';
import enPrivacy from './locales/en-IN/privacy.json';
import enSessions from './locales/en-IN/sessions.json';
import enCommunication from './locales/en-IN/communication.json';
import enVoice from './locales/en-IN/voice.json';
import enSense from './locales/en-IN/sense.json';
import enInterrupt from './locales/en-IN/interrupt.json';
import enGuardian from './locales/en-IN/guardian.json';
import enTakeover from './locales/en-IN/takeover.json';
import enRescue from './locales/en-IN/rescue.json';

import hiCommon from './locales/hi-IN/common.json';
import hiNavigation from './locales/hi-IN/navigation.json';
import hiLanding from './locales/hi-IN/landing.json';
import hiSystem from './locales/hi-IN/system.json';
import hiAccessibility from './locales/hi-IN/accessibility.json';
import hiAuth from './locales/hi-IN/auth.json';
import hiProfile from './locales/hi-IN/profile.json';
import hiFamily from './locales/hi-IN/family.json';
import hiContacts from './locales/hi-IN/contacts.json';
import hiPrivacy from './locales/hi-IN/privacy.json';
import hiSessions from './locales/hi-IN/sessions.json';
import hiCommunication from './locales/hi-IN/communication.json';
import hiVoice from './locales/hi-IN/voice.json';
import hiSense from './locales/hi-IN/sense.json';
import hiInterrupt from './locales/hi-IN/interrupt.json';
import hiGuardian from './locales/hi-IN/guardian.json';
import hiTakeover from './locales/hi-IN/takeover.json';
import hiRescue from './locales/hi-IN/rescue.json';

import teCommon from './locales/te-IN/common.json';
import teNavigation from './locales/te-IN/navigation.json';
import teLanding from './locales/te-IN/landing.json';
import teSystem from './locales/te-IN/system.json';
import teAccessibility from './locales/te-IN/accessibility.json';
import teAuth from './locales/te-IN/auth.json';
import teProfile from './locales/te-IN/profile.json';
import teFamily from './locales/te-IN/family.json';
import teContacts from './locales/te-IN/contacts.json';
import tePrivacy from './locales/te-IN/privacy.json';
import teSessions from './locales/te-IN/sessions.json';
import teCommunication from './locales/te-IN/communication.json';
import teVoice from './locales/te-IN/voice.json';
import teSense from './locales/te-IN/sense.json';
import teInterrupt from './locales/te-IN/interrupt.json';
import teGuardian from './locales/te-IN/guardian.json';
import teTakeover from './locales/te-IN/takeover.json';
import teRescue from './locales/te-IN/rescue.json';

import taCommon from './locales/ta-IN/common.json';
import taNavigation from './locales/ta-IN/navigation.json';
import taLanding from './locales/ta-IN/landing.json';
import taSystem from './locales/ta-IN/system.json';
import taAccessibility from './locales/ta-IN/accessibility.json';
import taAuth from './locales/ta-IN/auth.json';
import taProfile from './locales/ta-IN/profile.json';
import taFamily from './locales/ta-IN/family.json';
import taContacts from './locales/ta-IN/contacts.json';
import taPrivacy from './locales/ta-IN/privacy.json';
import taSessions from './locales/ta-IN/sessions.json';
import taCommunication from './locales/ta-IN/communication.json';
import taVoice from './locales/ta-IN/voice.json';
import taSense from './locales/ta-IN/sense.json';
import taInterrupt from './locales/ta-IN/interrupt.json';
import taGuardian from './locales/ta-IN/guardian.json';
import taTakeover from './locales/ta-IN/takeover.json';
import taRescue from './locales/ta-IN/rescue.json';

import bnCommon from './locales/bn-IN/common.json';
import bnNavigation from './locales/bn-IN/navigation.json';
import bnLanding from './locales/bn-IN/landing.json';
import bnSystem from './locales/bn-IN/system.json';
import bnAccessibility from './locales/bn-IN/accessibility.json';
import bnAuth from './locales/bn-IN/auth.json';
import bnProfile from './locales/bn-IN/profile.json';
import bnFamily from './locales/bn-IN/family.json';
import bnContacts from './locales/bn-IN/contacts.json';
import bnPrivacy from './locales/bn-IN/privacy.json';
import bnSessions from './locales/bn-IN/sessions.json';
import bnCommunication from './locales/bn-IN/communication.json';
import bnVoice from './locales/bn-IN/voice.json';
import bnSense from './locales/bn-IN/sense.json';
import bnInterrupt from './locales/bn-IN/interrupt.json';
import bnGuardian from './locales/bn-IN/guardian.json';
import bnTakeover from './locales/bn-IN/takeover.json';
import bnRescue from './locales/bn-IN/rescue.json';

export const resources = {
  'en-IN': {
    common: enCommon,
    navigation: enNavigation,
    landing: enLanding,
    system: enSystem,
    accessibility: enAccessibility,
    auth: enAuth,
    profile: enProfile,
    family: enFamily,
    contacts: enContacts,
    privacy: enPrivacy,
    sessions: enSessions,
    communication: enCommunication,
    voice: enVoice,
    sense: enSense,
    interrupt: enInterrupt,
    guardian: enGuardian,
    takeover: enTakeover,
    rescue: enRescue,
  },
  'hi-IN': {
    common: hiCommon,
    navigation: hiNavigation,
    landing: hiLanding,
    system: hiSystem,
    accessibility: hiAccessibility,
    auth: hiAuth,
    profile: hiProfile,
    family: hiFamily,
    contacts: hiContacts,
    privacy: hiPrivacy,
    sessions: hiSessions,
    communication: hiCommunication,
    voice: hiVoice,
    sense: hiSense,
    interrupt: hiInterrupt,
    guardian: hiGuardian,
    takeover: hiTakeover,
    rescue: hiRescue,
  },
  'te-IN': {
    common: teCommon,
    navigation: teNavigation,
    landing: teLanding,
    system: teSystem,
    accessibility: teAccessibility,
    auth: teAuth,
    profile: teProfile,
    family: teFamily,
    contacts: teContacts,
    privacy: tePrivacy,
    sessions: teSessions,
    communication: teCommunication,
    voice: teVoice,
    sense: teSense,
    interrupt: teInterrupt,
    guardian: teGuardian,
    takeover: teTakeover,
    rescue: teRescue,
  },
  'ta-IN': {
    common: taCommon,
    navigation: taNavigation,
    landing: taLanding,
    system: taSystem,
    accessibility: taAccessibility,
    auth: taAuth,
    profile: taProfile,
    family: taFamily,
    contacts: taContacts,
    privacy: taPrivacy,
    sessions: taSessions,
    communication: taCommunication,
    voice: taVoice,
    sense: taSense,
    interrupt: taInterrupt,
    guardian: taGuardian,
    takeover: taTakeover,
    rescue: taRescue,
  },
  'bn-IN': {
    common: bnCommon,
    navigation: bnNavigation,
    landing: bnLanding,
    system: bnSystem,
    accessibility: bnAccessibility,
    auth: bnAuth,
    profile: bnProfile,
    family: bnFamily,
    contacts: bnContacts,
    privacy: bnPrivacy,
    sessions: bnSessions,
    communication: bnCommunication,
    voice: bnVoice,
    sense: bnSense,
    interrupt: bnInterrupt,
    guardian: bnGuardian,
    takeover: bnTakeover,
    rescue: bnRescue,
  },
} as const;

export function syncDocumentLanguage(locale: SupportedLocale): void {
  if (typeof document !== 'undefined') {
    document.documentElement.lang = locale;
  }
}

export async function changeAppLanguage(locale: string): Promise<void> {
  if (!isSupportedLocale(locale)) return;
  saveStoredLocale(locale);
  syncDocumentLanguage(locale);
  await i18n.changeLanguage(locale);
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

i18n.on('languageChanged', (lng) => {
  if (isSupportedLocale(lng)) {
    saveStoredLocale(lng);
    syncDocumentLanguage(lng);
  }
});

export { i18n };
export default i18n;
