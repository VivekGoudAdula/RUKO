export type SupportedLocale = 'en-IN' | 'hi-IN' | 'te-IN' | 'ta-IN' | 'bn-IN';

export type TranslationNamespace =
  | 'common'
  | 'navigation'
  | 'landing'
  | 'system'
  | 'accessibility'
  | 'auth'
  | 'profile'
  | 'family'
  | 'contacts'
  | 'privacy'
  | 'sessions'
  | 'communication'
  | 'voice'
  | 'sense'
  | 'interrupt'
  | 'guardian'
  | 'takeover'
  | 'rescue';

export interface LanguageMetadata {
  locale: SupportedLocale;
  nativeName: string;
  englishName: string;
}
