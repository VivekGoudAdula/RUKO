import type { ReactElement, ReactNode } from 'react';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { GuardianSidebar } from '@/components/navigation/GuardianSidebar';
import { LanguageSelector } from '@/components/navigation/LanguageSelector';

export interface GuardianLayoutProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  previewMode?: boolean;
}

/**
 * Structured layout shell for future guardian monitoring workflows (Module 07).
 */
export function GuardianLayout({
  title,
  subtitle,
  children,
  previewMode = false,
}: GuardianLayoutProps): ReactElement {
  return (
    <div className="min-h-[420px] flex flex-col bg-background text-text-primary rounded-xl border border-border overflow-hidden">
      <header className="border-b border-border bg-surface px-4 sm:px-6 py-3.5 flex items-center justify-between gap-4">
        <RukoLogo size="sm" />
        <LanguageSelector id={previewMode ? 'guardian-preview-lang' : 'guardian-lang'} compact />
      </header>

      <div className="flex-1 mx-auto w-full max-w-[1280px] p-4 sm:p-6 flex flex-col md:flex-row gap-6">
        <GuardianSidebar />
        <section className="flex-1 min-w-0 space-y-5">
          <div className="space-y-1">
            <h2 className="font-display text-2xl font-bold text-text-primary">{title}</h2>
            {subtitle && <p className="text-sm text-text-secondary">{subtitle}</p>}
          </div>
          {children}
        </section>
      </div>
    </div>
  );
}
