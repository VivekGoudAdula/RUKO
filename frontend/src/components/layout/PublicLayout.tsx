import type { ReactElement, ReactNode } from 'react';
import { Footer } from '@/components/navigation/Footer';
import { Header } from '@/components/navigation/Header';
import { SkipLink } from '@/components/navigation/SkipLink';
import { useIsInsideAuthenticatedShell } from './ShellContext';

export interface PublicLayoutProps {
  children: ReactNode;
  hideHeader?: boolean;
  hideFooter?: boolean;
  logoOnlyHeader?: boolean;
  centerMain?: boolean;
}

/**
 * Public application shell with skip link, responsive header, main landmark, and footer.
 * When rendered inside AuthenticatedShell (e.g. shared settings routes), passes children through.
 */
export function PublicLayout({
  children,
  hideHeader = false,
  hideFooter = false,
  logoOnlyHeader = false,
  centerMain = false,
}: PublicLayoutProps): ReactElement {
  const insideAuthShell = useIsInsideAuthenticatedShell();
  if (insideAuthShell) {
    return <div className="px-4 sm:px-8 py-6 sm:py-8">{children}</div>;
  }

  return (
    <div className="min-h-screen flex flex-col bg-background text-text-primary">
      <SkipLink targetId="main-content" />
      {!hideHeader && <Header logoOnly={logoOnlyHeader} />}
      <main
        id="main-content"
        tabIndex={-1}
        className={
          centerMain
            ? 'flex-1 flex items-center justify-center px-4 py-6 focus:outline-none'
            : 'flex-1 focus:outline-none'
        }
      >
        {children}
      </main>
      {!hideFooter && <Footer />}
    </div>
  );
}
