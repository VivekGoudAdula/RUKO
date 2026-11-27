import type { ReactElement, ReactNode } from 'react';
import { Footer } from '@/components/navigation/Footer';
import { Header } from '@/components/navigation/Header';
import { SkipLink } from '@/components/navigation/SkipLink';

export interface PublicLayoutProps {
  children: ReactNode;
}

/**
 * Public application shell with skip link, responsive header, main landmark, and footer.
 */
export function PublicLayout({ children }: PublicLayoutProps): ReactElement {
  return (
    <div className="min-h-screen flex flex-col bg-background text-text-primary">
      <SkipLink targetId="main-content" />
      <Header />
      <main id="main-content" tabIndex={-1} className="flex-1 focus:outline-none">
        {children}
      </main>
      <Footer />
    </div>
  );
}
