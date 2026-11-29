import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { RukoLogo } from '@/components/brand/RukoLogo';

/**
 * Clean public top navigation bar: RUKO logo on the left, Sign in button on the right.
 */
export function Header(): ReactElement {
  const { t } = useTranslation('navigation');

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-surface/95 backdrop-blur-sm">
      <div className="mx-auto max-w-[1280px] px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link
          to="/"
          aria-label="RUKO Home"
          className="inline-flex items-center min-h-[44px] rounded-md px-1"
        >
          <RukoLogo size="sm" />
        </Link>

        <Link
          to="/login"
          className="min-h-[44px] inline-flex items-center justify-center rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong transition-colors"
        >
          {t('links.login')}
        </Link>
      </div>
    </header>
  );
}
