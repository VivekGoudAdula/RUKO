import type { ReactElement, ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { RukoLogo } from '@/components/brand/RukoLogo';
import {
  GUARDIAN_LIVE_ITEMS,
  GuardianSidebar,
} from '@/components/navigation/GuardianSidebar';
import { LanguageSelector } from '@/components/navigation/LanguageSelector';
import { SkipLink } from '@/components/navigation/SkipLink';
import { useAuth } from '@/features/auth/context/AuthContext';
import { cn } from '@/lib/cn';
import { useIsInsideAuthenticatedShell } from './ShellContext';

export interface GuardianLayoutProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  previewMode?: boolean;
}

/**
 * Structured layout shell for guardian monitoring and account workflows.
 */
export function GuardianLayout({
  title,
  subtitle,
  children,
  previewMode = false,
}: GuardianLayoutProps): ReactElement {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { t } = useTranslation('navigation');
  const insideAuthShell = useIsInsideAuthenticatedShell();

  if (insideAuthShell && !previewMode) {
    return (
      <div className="mx-auto w-full max-w-5xl px-4 sm:px-8 py-6 sm:py-8 space-y-5">
        <div className="space-y-1">
          <h1 className="font-display text-2xl font-bold text-text-primary">{title}</h1>
          {subtitle && <p className="text-sm text-text-secondary">{subtitle}</p>}
        </div>
        {children}
      </div>
    );
  }

  const sidebarItems = previewMode
    ? undefined
    : GUARDIAN_LIVE_ITEMS(location.pathname, {
        overview: t('links.guardianOverview'),
        connect: t('links.guardianConnect'),
        privacy: t('links.privacy'),
        profile: t('links.profile'),
      });

  const handleLogout = async (): Promise<void> => {
    await logout();
    navigate('/login');
  };

  return (
    <div
      className={cn(
        'flex flex-col bg-background text-text-primary',
        previewMode
          ? 'min-h-[420px] rounded-xl border border-border overflow-hidden'
          : 'min-h-screen',
      )}
    >
      {!previewMode && <SkipLink targetId="guardian-main-content" />}

      <header className="border-b border-border bg-surface px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
        <Link to={previewMode ? '#' : '/guardian'} className="inline-flex items-center min-h-[44px]">
          <RukoLogo size="sm" />
        </Link>
        <div className="flex items-center gap-2">
          <LanguageSelector id={previewMode ? 'guardian-preview-lang' : 'guardian-lang'} compact />
          {!previewMode && user && (
            <button
              type="button"
              onClick={() => {
                void handleLogout();
              }}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-md border border-border bg-surface px-3 py-2 text-sm font-medium text-text-primary hover:bg-surface-muted cursor-pointer"
            >
              <LogOut className="w-4 h-4" aria-hidden="true" />
              <span>{t('links.logout')}</span>
            </button>
          )}
        </div>
      </header>

      <div className="flex-1 mx-auto w-full max-w-[1280px] p-4 sm:p-6 flex flex-col md:flex-row gap-6">
        <GuardianSidebar
          items={sidebarItems}
          heading={previewMode ? 'Guardian Console (Preview)' : t('guardianConsoleHeading')}
        />
        <main id={previewMode ? undefined : 'guardian-main-content'} className="flex-1 min-w-0 space-y-5">
          <div className="space-y-1">
            {previewMode ? (
              <h2 className="font-display text-2xl font-bold text-text-primary">{title}</h2>
            ) : (
              <h1 className="font-display text-2xl font-bold text-text-primary">{title}</h1>
            )}
            {subtitle && <p className="text-sm text-text-secondary">{subtitle}</p>}
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
