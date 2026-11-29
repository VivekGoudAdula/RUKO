import type { ReactElement, ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, SlidersHorizontal } from 'lucide-react';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { LanguageSelector } from '@/components/navigation/LanguageSelector';
import { SkipLink } from '@/components/navigation/SkipLink';
import { cn } from '@/lib/cn';
import { useIsInsideAuthenticatedShell } from './ShellContext';

export interface ElderLayoutProps {
  title: string;
  children: ReactNode;
  backTo?: string;
  backLabel?: string;
  previewMode?: boolean;
  headerActions?: ReactNode;
  wide?: boolean;
}

/**
 * Simplified, high-readability layout for elder-facing workflows.
 * Minimizes distractions and prioritizes large controls and clear return paths.
 */
export function ElderLayout({
  title,
  children,
  backTo = '/',
  backLabel = 'Return home',
  previewMode = false,
  headerActions,
  wide = false,
}: ElderLayoutProps): ReactElement {
  const insideAuthShell = useIsInsideAuthenticatedShell();

  if (insideAuthShell && !previewMode) {
    return (
      <div
        className={cn(
          'mx-auto w-full px-4 sm:px-6 lg:px-8 py-5 space-y-5',
          wide ? 'max-w-[1440px]' : 'max-w-7xl',
        )}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="font-display text-3xl font-bold text-text-primary leading-tight">
            {title}
          </h1>
          {headerActions && <div className="flex items-center gap-2 flex-wrap">{headerActions}</div>}
        </div>
        {children}
      </div>
    );
  }

  return (
    <div
      className={cn(
        'flex flex-col bg-background text-text-primary',
        previewMode
          ? 'min-h-[420px] rounded-xl border border-border overflow-hidden'
          : 'min-h-screen',
      )}
    >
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

        <div className="flex items-center gap-2 flex-wrap">
          {headerActions}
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

      <main
        id={previewMode ? undefined : 'elder-main-content'}
        className="flex-1 mx-auto w-full max-w-2xl px-4 sm:px-6 py-8 space-y-6"
      >
        {previewMode ? (
          <h2 className="font-display text-3xl font-bold text-text-primary leading-tight">
            {title}
          </h2>
        ) : (
          <h1 className="font-display text-3xl font-bold text-text-primary leading-tight">
            {title}
          </h1>
        )}
        {children}
      </main>
    </div>
  );
}
