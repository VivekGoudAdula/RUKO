import type { ReactElement, ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, SlidersHorizontal } from 'lucide-react';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { LanguageSelector } from '@/components/navigation/LanguageSelector';
import { SkipLink } from '@/components/navigation/SkipLink';

export interface ElderLayoutProps {
  title: string;
  children: ReactNode;
  backTo?: string;
  backLabel?: string;
  previewMode?: boolean;
}

/**
 * Simplified, high-readability layout for future elder-facing workflows.
 * Minimizes distractions and prioritizes large controls and clear return paths.
 */
export function ElderLayout({
  title,
  children,
  backTo = '/',
  backLabel = 'Return home',
  previewMode = false,
}: ElderLayoutProps): ReactElement {
  return (
    <div className="min-h-[420px] flex flex-col bg-background text-text-primary rounded-xl border border-border overflow-hidden">
      {!previewMode && <SkipLink targetId="elder-main-content" />}

      <header className="border-b border-border bg-surface px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          {previewMode ? (
            <span className="inline-flex items-center gap-1.5 text-base font-semibold text-primary-strong">
              <ArrowLeft className="w-5 h-5" aria-hidden="true" />
              {backLabel}
            </span>
          ) : (
            <Link
              to={backTo}
              className="min-h-[48px] inline-flex items-center gap-2 rounded-lg px-3 py-2 text-base font-semibold text-primary-strong hover:bg-primary-soft"
            >
              <ArrowLeft className="w-5 h-5" aria-hidden="true" />
              {backLabel}
            </Link>
          )}
          <RukoLogo size="sm" showWordmark={false} />
        </div>

        <div className="flex items-center gap-2">
          <LanguageSelector id={previewMode ? 'elder-preview-lang' : 'elder-lang'} compact />
          {!previewMode && (
            <Link
              to="/settings/accessibility"
              aria-label="Accessibility settings"
              className="min-h-[48px] min-w-[48px] inline-flex items-center justify-center rounded-lg border border-border bg-surface text-text-primary hover:bg-surface-muted"
            >
              <SlidersHorizontal className="w-5 h-5" aria-hidden="true" />
            </Link>
          )}
        </div>
      </header>

      <div
        id={previewMode ? undefined : 'elder-main-content'}
        className="flex-1 mx-auto w-full max-w-2xl px-4 sm:px-6 py-8 space-y-6"
      >
        <h2 className="font-display text-3xl font-bold text-text-primary leading-tight">
          {title}
        </h2>
        {children}
      </div>
    </div>
  );
}
