import { lazy, Suspense, type ReactElement } from 'react';
import { createBrowserRouter, RouterProvider, type RouteObject } from 'react-router-dom';
import { ENABLE_UI_PREVIEW } from '@/config/appConfig';
import { AuthenticatedShell } from '@/components/layout/AuthenticatedShell';
import { useAuth } from '@/features/auth/context/AuthContext';
import { ProtectedRoute } from '@/features/auth/components/ProtectedRoute';
import { Phase3NoticePage } from '@/features/phase/Phase3NoticePage';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';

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
const LoginPage = lazy(() =>
  import('@/features/auth/pages/LoginPage').then((m) => ({
    default: m.LoginPage,
  })),
);
const RegisterPage = lazy(() =>
  import('@/features/auth/pages/RegisterPage').then((m) => ({
    default: m.RegisterPage,
  })),
);
const ProfileSettingsPage = lazy(() =>
  import('@/features/profile/pages/ProfileSettingsPage').then((m) => ({
    default: m.ProfileSettingsPage,
  })),
);
const PrivacySettingsPage = lazy(() =>
  import('@/features/privacy/pages/PrivacySettingsPage').then((m) => ({
    default: m.PrivacySettingsPage,
  })),
);
const ElderProtectHomePage = lazy(() =>
  import('@/features/protection/pages/ElderProtectHomePage').then((m) => ({
    default: m.ElderProtectHomePage,
  })),
);
const ProtectionSessionPage = lazy(() =>
  import('@/features/protection/pages/ProtectionSessionPage').then((m) => ({
    default: m.ProtectionSessionPage,
  })),
);
const ElderFamilyPage = lazy(() =>
  import('@/features/family/pages/ElderFamilyPage').then((m) => ({
    default: m.ElderFamilyPage,
  })),
);
const TrustedContactsPage = lazy(() =>
  import('@/features/contacts/pages/TrustedContactsPage').then((m) => ({
    default: m.TrustedContactsPage,
  })),
);
const GuardianDashboardPage = lazy(() =>
  import('@/features/guardian/pages/GuardianDashboardPage').then((m) => ({
    default: m.GuardianDashboardPage,
  })),
);
const GuardianConnectPage = lazy(() =>
  import('@/features/guardian/pages/GuardianConnectPage').then((m) => ({
    default: m.GuardianConnectPage,
  })),
);
const GuardianAlertDetailPage = lazy(() =>
  import('@/features/guardian/pages/GuardianAlertDetailPage').then((m) => ({
    default: m.GuardianAlertDetailPage,
  })),
);
const CallerConsolePage = lazy(() =>
  import('@/features/communication/pages/CallerConsolePage').then((m) => ({
    default: m.CallerConsolePage,
  })),
);
const LiveCallPage = lazy(() =>
  import('@/features/communication/pages/LiveCallPage').then((m) => ({
    default: m.LiveCallPage,
  })),
);
const SpeakerphoneListenPage = lazy(() =>
  import('@/features/voice/pages/SpeakerphoneListenPage').then((m) => ({
    default: m.SpeakerphoneListenPage,
  })),
);
const IncidentsListPage = lazy(() =>
  import('@/features/rescue/pages/IncidentsListPage').then((m) => ({
    default: m.IncidentsListPage,
  })),
);
const IncidentDetailPage = lazy(() =>
  import('@/features/rescue/pages/IncidentDetailPage').then((m) => ({
    default: m.IncidentDetailPage,
  })),
);
const IncidentReportPage = lazy(() =>
  import('@/features/rescue/pages/IncidentReportPage').then((m) => ({
    default: m.IncidentReportPage,
  })),
);
const EvaluationLabPage = lazy(() =>
  import('@/features/evaluation/pages/EvaluationLabPage').then((m) => ({
    default: m.EvaluationLabPage,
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

function withLoader(element: ReactElement): ReactElement {
  return <Suspense fallback={<PageLoader />}>{element}</Suspense>;
}

function RoleAwareRoute({ element }: { element: ReactElement }): ReactElement {
  const { user, loading } = useAuth();
  if (loading) {
    return <PageLoader />;
  }
  if (user) {
    return <AuthenticatedShell>{withLoader(element)}</AuthenticatedShell>;
  }
  return withLoader(element);
}

function Phase3Route({
  feature,
  children,
}: {
  feature: 'guardianPairing' | 'guardianDashboard';
  children: ReactElement;
}): ReactElement {
  const { features } = useProductFeatures();
  if (!features[feature]) {
    return <Phase3NoticePage />;
  }
  return children;
}

const routes: RouteObject[] = [
  { path: '/', element: withLoader(<LandingPage />) },
  { path: '/login', element: withLoader(<LoginPage />) },
  { path: '/register', element: withLoader(<RegisterPage />) },
  { path: '/system', element: <RoleAwareRoute element={<SystemPage />} /> },
  { path: '/evaluation', element: <RoleAwareRoute element={<EvaluationLabPage />} /> },
  { path: '/settings/accessibility', element: <RoleAwareRoute element={<AccessibilitySettingsPage />} /> },
  {
    element: (
      <ProtectedRoute>
        <AuthenticatedShell />
      </ProtectedRoute>
    ),
    children: [
      { path: '/settings/profile', element: withLoader(<ProfileSettingsPage />) },
      { path: '/settings/privacy', element: withLoader(<PrivacySettingsPage />) },
      { path: '/protect/sessions/:sessionId', element: withLoader(<ProtectionSessionPage />) },
      { path: '/caller', element: withLoader(<CallerConsolePage />) },
      {
        path: '/protect',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <ElderProtectHomePage />
          </ProtectedRoute>,
        ),
      },
      {
        path: '/protect/listen',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <SpeakerphoneListenPage />
          </ProtectedRoute>,
        ),
      },
      {
        path: '/protect/incidents',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <IncidentsListPage />
          </ProtectedRoute>,
        ),
      },
      {
        path: '/protect/incidents/:incidentId',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <IncidentDetailPage />
          </ProtectedRoute>,
        ),
      },
      {
        path: '/protect/incidents/:incidentId/report',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <IncidentReportPage />
          </ProtectedRoute>,
        ),
      },
      {
        path: '/protect/family',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <Phase3Route feature="guardianPairing">
              <ElderFamilyPage />
            </Phase3Route>
          </ProtectedRoute>,
        ),
      },
      {
        path: '/protect/contacts',
        element: withLoader(
          <ProtectedRoute requiredRole="elder">
            <TrustedContactsPage />
          </ProtectedRoute>,
        ),
      },
      {
        path: '/guardian',
        element: withLoader(
          <ProtectedRoute requiredRole="guardian">
            <Phase3Route feature="guardianDashboard">
              <GuardianDashboardPage />
            </Phase3Route>
          </ProtectedRoute>,
        ),
      },
      {
        path: '/guardian/connect',
        element: withLoader(
          <ProtectedRoute requiredRole="guardian">
            <Phase3Route feature="guardianPairing">
              <GuardianConnectPage />
            </Phase3Route>
          </ProtectedRoute>,
        ),
      },
      {
        path: '/guardian/alerts/:alertId',
        element: withLoader(
          <ProtectedRoute requiredRole="guardian">
            <Phase3Route feature="guardianDashboard">
              <GuardianAlertDetailPage />
            </Phase3Route>
          </ProtectedRoute>,
        ),
      },
    ],
  },
  {
    path: '/call/:callId',
    element: withLoader(
      <ProtectedRoute>
        <LiveCallPage />
      </ProtectedRoute>,
    ),
  },
];

if (ENABLE_UI_PREVIEW) {
  routes.push({
    path: '/ui-preview',
    element: withLoader(<UIPreviewPage />),
  });
}

routes.push({
  path: '*',
  element: withLoader(<NotFoundPage />),
});

// eslint-disable-next-line react-refresh/only-export-components
export const appRouter = createBrowserRouter(routes);

export function AppRouter(): ReactElement {
  return <RouterProvider router={appRouter} />;
}
