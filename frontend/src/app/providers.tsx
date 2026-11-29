import type { ReactElement, ReactNode } from 'react';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { AuthProvider } from '@/features/auth/context/AuthContext';
import { ProductPhaseProvider } from '@/features/phase/ProductPhaseContext';

interface ProvidersProps {
  children: ReactNode;
}

/**
 * Root providers wrapper.
 * Wraps the application with AccessibilityProvider, ProductPhaseProvider, and AuthProvider.
 */
export function Providers({ children }: ProvidersProps): ReactElement {
  return (
    <AccessibilityProvider>
      <ProductPhaseProvider>
        <AuthProvider>{children}</AuthProvider>
      </ProductPhaseProvider>
    </AccessibilityProvider>
  );
}
