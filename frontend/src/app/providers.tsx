import type { ReactElement, ReactNode } from 'react';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';

interface ProvidersProps {
  children: ReactNode;
}

/**
 * Root providers wrapper.
 * Wraps the application with AccessibilityProvider (preferences + document attributes).
 */
export function Providers({ children }: ProvidersProps): ReactElement {
  return <AccessibilityProvider>{children}</AccessibilityProvider>;
}
