import type { ReactElement, ReactNode } from 'react';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { AuthProvider } from '@/features/auth/context/AuthContext';

interface ProvidersProps {
  children: ReactNode;
}

/**
 * Root providers wrapper.
 * Wraps the application with AccessibilityProvider and AuthProvider.
 */
export function Providers({ children }: ProvidersProps): ReactElement {
  return (
    <AccessibilityProvider>
      <AuthProvider>{children}</AuthProvider>
    </AccessibilityProvider>
  );
}
