import type { ReactElement } from 'react';
import { Globe } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/cn';
import { changeAppLanguage } from '@/i18n';
import { SUPPORTED_LANGUAGES } from '@/i18n/languageRegistry';

export interface LanguageSelectorProps {
  id?: string;
  compact?: boolean;
  className?: string;
}

/**
 * Accessible language selector displaying native script names without flags.
 * Preserves the current route when switching languages.
 */
export function LanguageSelector({
  id = 'ruko-language-select',
  compact = false,
  className,
}: LanguageSelectorProps): ReactElement {
  const { t, i18n } = useTranslation('navigation');

  return (
    <div className={cn('inline-flex items-center gap-2', className)}>
      <Globe className="w-4 h-4 text-text-secondary shrink-0" aria-hidden="true" />
      <label htmlFor={id} className="sr-only">
        {t('languageLabel')}
      </label>
      <select
        id={id}
        aria-label={t('languageLabel')}
        value={i18n.language}
        onChange={(event) => {
          void changeAppLanguage(event.target.value);
        }}
        className={cn(
          'min-h-[44px] rounded-md border border-border-strong bg-surface px-2.5 py-1.5',
          'text-sm font-medium text-text-primary cursor-pointer',
          'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-1',
          compact ? 'max-w-[132px]' : 'min-w-[130px]',
        )}
      >
        {SUPPORTED_LANGUAGES.map((lang) => (
          <option key={lang.locale} value={lang.locale}>
            {lang.nativeName}
          </option>
        ))}
      </select>
    </div>
  );
}
