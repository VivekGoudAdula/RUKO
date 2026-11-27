/**
 * RUKO Frontend — Application router.
 *
 * Defines all implemented and future routes.
 * Future routes are documented but NOT implemented as fake screens.
 */

import { lazy, Suspense, type ReactElement } from 'react';
import { createBrowserRouter, RouterProvider } from 'react-router-dom';

// Lazily loaded page components for code splitting.
const FoundationPage = lazy(() =>
  import('@/features/foundation/pages/FoundationPage').then((m) => ({
    default: m.FoundationPage,
  }))
);
const SystemPage = lazy(() =>
  import('@/features/foundation/pages/SystemPage').then((m) => ({
    default: m.SystemPage,
  }))
);
const NotFoundPage = lazy(() =>
  import('@/features/foundation/pages/NotFoundPage').then((m) => ({
    default: m.NotFoundPage,
  }))
);

function PageLoader(): ReactElement {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        backgroundColor: '#F8FAFC',
        color: '#526471',
        fontFamily: 'system-ui, sans-serif',
      }}
    >
      Loading…
    </div>
  );
}

const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <Suspense fallback={<PageLoader />}>
        <FoundationPage />
      </Suspense>
    ),
  },
  {
    path: '/system',
    element: (
      <Suspense fallback={<PageLoader />}>
        <SystemPage />
      </Suspense>
    ),
  },
  /*
   * FUTURE ROUTES — Not implemented in Module 00.
   * These will be enabled when their respective modules are built.
   *
   * { path: '/protect', element: ... }   // Module 03 — Ruko Screen
   * { path: '/call',    element: ... }   // Module 03 — Ruko Screen
   * { path: '/guardian', element: ... }  // Module 07 — Ruko Guardian
   * { path: '/incidents', element: ... } // Module 09 — Ruko Rescue
   * { path: '/lab', element: ... }       // Module 10 — Ruko Evaluation Lab
   */
  {
    path: '*',
    element: (
      <Suspense fallback={<PageLoader />}>
        <NotFoundPage />
      </Suspense>
    ),
  },
]);

export function AppRouter(): ReactElement {
  return <RouterProvider router={router} />;
}
