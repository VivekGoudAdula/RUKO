import { lazy, Suspense, type ReactElement } from 'react';
import { createBrowserRouter, RouterProvider, type RouteObject } from 'react-router-dom';
import { ENABLE_UI_PREVIEW } from '@/config/appConfig';

const LandingPage = lazy(() =>
  import('@/features/landing/pages/LandingPage').then((m) => ({
    default: m.LandingPage,
  })),
);
const SystemPage = lazy(() =>
  import('@/features/foundation/pages/SystemPage').then((m) => ({
    default: m.SystemPage,
  })),
);
const AccessibilitySettingsPage = lazy(() =>
  import('@/features/accessibility/pages/AccessibilitySettingsPage').then((m) => ({
    default: m.AccessibilitySettingsPage,
  })),
);
const UIPreviewPage = lazy(() =>
  import('@/features/ui-preview/pages/UIPreviewPage').then((m) => ({
    default: m.UIPreviewPage,
  })),
);
const NotFoundPage = lazy(() =>
  import('@/features/foundation/pages/NotFoundPage').then((m) => ({
    default: m.NotFoundPage,
  })),
);

function PageLoader(): ReactElement {
  return (
    <div
      role="status"
      className="flex items-center justify-center min-h-screen bg-background text-text-secondary"
    >
      Loading…
    </div>
  );
}

const routes: RouteObject[] = [
  {
    path: '/',
    element: (
      <Suspense fallback={<PageLoader />}>
        <LandingPage />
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
  {
    path: '/settings/accessibility',
    element: (
      <Suspense fallback={<PageLoader />}>
        <AccessibilitySettingsPage />
      </Suspense>
    ),
  },
];

if (ENABLE_UI_PREVIEW) {
  routes.push({
    path: '/ui-preview',
    element: (
      <Suspense fallback={<PageLoader />}>
        <UIPreviewPage />
      </Suspense>
    ),
  });
}

/*
 * FUTURE ROUTES — Not implemented in Module 01.
 * { path: '/protect', ... }   // Module 03 — Ruko Screen
 * { path: '/call', ... }      // Module 03 — Ruko Screen
 * { path: '/guardian', ... }  // Module 07 — Ruko Guardian
 * { path: '/incidents', ... } // Module 09 — Ruko Rescue
 * { path: '/lab', ... }       // Module 10 — Ruko Evaluation Lab
 */
routes.push({
  path: '*',
  element: (
    <Suspense fallback={<PageLoader />}>
      <NotFoundPage />
    </Suspense>
  ),
});

const router = createBrowserRouter(routes);

export function AppRouter(): ReactElement {
  return <RouterProvider router={router} />;
}
