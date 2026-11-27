/**
 * RUKO Frontend — Root application component.
 */

import type { ReactElement } from 'react';
import { ErrorBoundary } from '@/components/feedback/ErrorBoundary';
import { Providers } from './providers';
import { AppRouter } from './router';

export function App(): ReactElement {
  return (
    <ErrorBoundary>
      <Providers>
        <AppRouter />
      </Providers>
    </ErrorBoundary>
  );
}
