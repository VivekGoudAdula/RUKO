import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { APP_VERSION, ENABLE_UI_PREVIEW } from '@/config/appConfig';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { LanguageSelector } from './LanguageSelector';

/**
 * Honest, accessible footer with internal links and prototype notice.
 */
export function Footer(): ReactElement {
  const { t } = useTranslation('navigation');

  return (
    <footer className="border-t border-border bg-surface">
      <div className="mx-auto max-w-[1280px] px-4 sm:px-6 lg:px-8 py-10 space-y-6">
        <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-6">
          <div className="space-y-2.5 max-w-md">
            <RukoLogo size="sm" />
            <p className="text-sm text-text-secondary leading-relaxed">
              {t('footer.description')}
            </p>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center gap-4">
            <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-6 gap-y-2">
              <Link
                to="/login"
                className="min-h-[44px] inline-flex items-center text-sm font-medium text-text-secondary hover:text-primary"
              >
                {t('links.login')}
              </Link>
              <Link
                to="/register"
                className="min-h-[44px] inline-flex items-center text-sm font-medium text-text-secondary hover:text-primary"
              >
                {t('links.register')}
              </Link>
              <Link
                to="/settings/accessibility"
                className="min-h-[44px] inline-flex items-center text-sm font-medium text-text-secondary hover:text-primary"
              >
                {t('links.accessibility')}
              </Link>
              <Link
                to="/system"
                className="min-h-[44px] inline-flex items-center text-sm font-medium text-text-secondary hover:text-primary"
              >
                {t('links.system')}
              </Link>
              <Link
                to="/evaluation"
                className="min-h-[44px] inline-flex items-center text-sm font-medium text-text-secondary hover:text-primary"
              >
                Evaluation Lab
              </Link>
              {ENABLE_UI_PREVIEW && (
                <Link
                  to="/ui-preview"
                  className="min-h-[44px] inline-flex items-center text-sm font-medium text-text-secondary hover:text-primary"
                >
                  {t('links.uiPreview')}
                </Link>
              )}
            </nav>
            <LanguageSelector id="footer-lang" compact />
          </div>
        </div>

        <div className="border-t border-border pt-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 text-xs text-text-muted">
          <p className="max-w-2xl leading-relaxed">{t('footer.prototypeNotice')}</p>
          <p className="whitespace-nowrap">
            {t('footer.version', { version: APP_VERSION })} &middot; {t('footer.hackathon')}
          </p>
        </div>
      </div>
    </footer>
  );
}
