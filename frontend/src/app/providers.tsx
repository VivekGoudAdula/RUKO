/**
 * RUKO Frontend — Application providers wrapper.
 *
 * Wraps the application with shared context providers.
 * Additional providers (Zustand, auth, i18n) will be added
 * in future modules as requirements emerge.
 */

import type { ReactElement, ReactNode } from 'react';

interface ProvidersProps {
  children: ReactNode;
}

/**
 * Root providers wrapper.
 *
 * Currently minimal — React Router is added at the router level.
 * Global state, auth and locale providers will be added in Modules 01–02.
 */
export function Providers({ children }: ProvidersProps): ReactElement {
  return <>{children}</>;
}
