export type SupportedLocale = 'en-IN' | 'hi-IN' | 'te-IN' | 'ta-IN' | 'bn-IN';

export type TranslationNamespace =
  | 'common'
  | 'navigation'
  | 'landing'
  | 'system'
  | 'accessibility';

export interface LanguageMetadata {
  locale: SupportedLocale;
  nativeName: string;
  englishName: string;
}
