/**
 * RUKO Frontend — Root application component.
 */

import type { ReactElement } from 'react';
import { ErrorBoundary } from '@/components/feedback/ErrorBoundary';
import { CallProvider } from '@/features/communication/context/CallContext';
import { IncomingCallOverlay } from '@/features/communication/components/IncomingCallOverlay';
import { Providers } from './providers';
import { appRouter, AppRouter } from './router';

export function App(): ReactElement {
  return (
    <ErrorBoundary>
      <Providers>
        <CallProvider
          onNavigateToCall={(callId) => {
            void appRouter.navigate(`/call/${callId}`);
          }}
        >
          <AppRouter />
          <IncomingCallOverlay />
        </CallProvider>
      </Providers>
    </ErrorBoundary>
  );
}
