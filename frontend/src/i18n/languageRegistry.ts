import type { LanguageMetadata, SupportedLocale, TranslationNamespace } from './types';

export const DEFAULT_LOCALE: SupportedLocale = 'en-IN';

export const SUPPORTED_LANGUAGES: readonly LanguageMetadata[] = [
  { locale: 'en-IN', nativeName: 'English', englishName: 'English' },
  { locale: 'hi-IN', nativeName: 'हिंदी', englishName: 'Hindi' },
  { locale: 'te-IN', nativeName: 'తెలుగు', englishName: 'Telugu' },
  { locale: 'ta-IN', nativeName: 'தமிழ்', englishName: 'Tamil' },
  { locale: 'bn-IN', nativeName: 'বাংলা', englishName: 'Bengali' },
] as const;

export const SUPPORTED_LOCALES: readonly SupportedLocale[] = SUPPORTED_LANGUAGES.map(
  (item) => item.locale,
);

export const TRANSLATION_NAMESPACES: readonly TranslationNamespace[] = [
  'common',
  'navigation',
  'landing',
  'system',
  'accessibility',
  'auth',
  'profile',
  'family',
  'contacts',
  'privacy',
  'sessions',
  'communication',
  'voice',
  'sense',
  'interrupt',
  'guardian',
  'takeover',
  'rescue',
] as const;

export function isSupportedLocale(value: unknown): value is SupportedLocale {
  return typeof value === 'string' && SUPPORTED_LOCALES.includes(value as SupportedLocale);
}
