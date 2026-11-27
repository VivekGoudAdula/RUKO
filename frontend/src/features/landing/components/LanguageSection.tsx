import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { changeAppLanguage } from '@/i18n';
import { SUPPORTED_LANGUAGES } from '@/i18n/languageRegistry';
import { cn } from '@/lib/cn';
import { PageContainer } from '@/components/layout/PageContainer';

/**
 * Showcases the 5 interface languages supported in Module 01,
 * while clarifying that speech recognition is planned for Modules 04 & 06.
 */
export function LanguageSection(): ReactElement {
  const { t, i18n } = useTranslation('landing');

  return (
    <section className="py-14 sm:py-16 border-y border-border bg-surface">
      <PageContainer>
        <div className="max-w-2xl space-y-2 mb-8">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-text-primary">
            {t('languages.heading')}
          </h2>
          <p className="text-base text-text-secondary leading-relaxed">
            {t('languages.subheading')}
          </p>
        </div>

        <div className="flex flex-wrap gap-3 mb-4">
          {SUPPORTED_LANGUAGES.map((lang) => {
            const active = i18n.language === lang.locale;
            return (
              <button
                key={lang.locale}
                type="button"
                aria-pressed={active}
                onClick={() => {
                  void changeAppLanguage(lang.locale);
                }}
                className={cn(
                  'min-h-[48px] rounded-lg border px-5 py-2.5 text-base font-medium transition-colors cursor-pointer',
                  active
                    ? 'border-primary bg-primary-soft text-primary-strong font-semibold'
                    : 'border-border bg-background text-text-primary hover:bg-surface-muted',
                )}
              >
                {lang.nativeName}
              </button>
            );
          })}
        </div>

        <p className="text-sm text-text-muted">{t('languages.note')}</p>
      </PageContainer>
    </section>
  );
}
