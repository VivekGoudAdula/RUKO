import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { changeAppLanguage } from '@/i18n';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { AuthProvider } from '@/features/auth/context/AuthContext';
import { AccessibilitySettingsPage } from '@/features/accessibility/pages/AccessibilitySettingsPage';
import { AuthenticatedShell } from '@/components/layout/AuthenticatedShell';

describe('Navigation & Role-Based Shell', () => {
  beforeEach(async () => {
    await changeAppLanguage('en-IN');
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve({ error: { code: 'UNAUTHORIZED', message: 'Not signed in' } }),
      }),
    );
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
    vi.resetModules();
  });

  it('renders clean public header with only RUKO logo and Sign in button', () => {
    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/settings/accessibility']}>
            <AccessibilitySettingsPage />
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    expect(screen.getByRole('link', { name: /Skip to main content/i })).toHaveAttribute(
      'href',
      '#main-content',
    );
    const header = screen.getByRole('banner');
    expect(header).toHaveTextContent(/Sign in/i);
    expect(header).not.toHaveTextContent(/System status/i);
    expect(header).not.toHaveTextContent(/Create account/i);
  });

  it('renders persistent elder sidebar in Phase 2 without My family or diagnostics', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        headers: { get: () => 'application/json' },
        json: () =>
          Promise.resolve({
            id: 'e1',
            username: 'asha',
            display_name: 'Asha Devi',
            role: 'elder',
            preferred_locale: 'en-IN',
            is_active: true,
          }),
      }),
    );

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/settings/profile']}>
            <Routes>
              <Route element={<AuthenticatedShell />}>
                <Route path="/settings/profile" element={<div>Profile content</div>} />
              </Route>
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    const nav = await screen.findByRole('navigation', { name: /Protection Console/i });
    expect(nav).toHaveTextContent(/Overview/i);
    expect(nav).toHaveTextContent(/Protection/i);
    expect(nav).toHaveTextContent(/Trusted contacts/i);
    expect(nav).toHaveTextContent(/Incident reports/i);
    expect(nav).not.toHaveTextContent(/My family/i);
    expect(nav).not.toHaveTextContent(/System status/i);
    expect(nav).not.toHaveTextContent(/Evaluation Lab/i);
    expect(screen.getByRole('button', { name: /Sign out/i })).toBeInTheDocument();
  });

  it('renders simplified guardian sidebar in Phase 2 and opens mobile drawer', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        headers: { get: () => 'application/json' },
        json: () =>
          Promise.resolve({
            id: 'g1',
            username: 'meera',
            display_name: 'Meera',
            role: 'guardian',
            preferred_locale: 'en-IN',
            is_active: true,
          }),
      }),
    );

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/settings/privacy']}>
            <Routes>
              <Route element={<AuthenticatedShell />}>
                <Route path="/settings/privacy" element={<div>Privacy content</div>} />
              </Route>
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    const nav = await screen.findByRole('navigation', { name: /Guardian Console/i });
    expect(nav).toHaveTextContent(/Overview/i);
    expect(nav).not.toHaveTextContent(/Connected family/i);
    expect(nav).not.toHaveTextContent(/Safety alerts/i);
    expect(nav).not.toHaveTextContent(/Incident reports/i);
    expect(nav).not.toHaveTextContent(/System status/i);

    await userEvent.click(screen.getByRole('button', { name: /Open navigation menu/i }));
    expect(screen.getByRole('button', { name: /Close navigation menu/i })).toBeInTheDocument();
  });

  it('restores guardian sidebar links when VITE_RUKO_PRODUCT_PHASE=3', async () => {
    vi.stubEnv('VITE_RUKO_PRODUCT_PHASE', '3');
    vi.resetModules();
    const { AuthenticatedShell: FreshShell } = await import(
      '@/components/layout/AuthenticatedShell'
    );
    const { AuthProvider: FreshAuthProvider } = await import(
      '@/features/auth/context/AuthContext'
    );

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        headers: { get: () => 'application/json' },
        json: () =>
          Promise.resolve({
            id: 'g1',
            username: 'meera',
            display_name: 'Meera',
            role: 'guardian',
            preferred_locale: 'en-IN',
            is_active: true,
          }),
      }),
    );

    render(
      <AccessibilityProvider>
        <FreshAuthProvider>
          <MemoryRouter initialEntries={['/settings/privacy']}>
            <Routes>
              <Route element={<FreshShell />}>
                <Route path="/settings/privacy" element={<div>Privacy content</div>} />
              </Route>
            </Routes>
          </MemoryRouter>
        </FreshAuthProvider>
      </AccessibilityProvider>,
    );

    const nav = await screen.findByRole('navigation', { name: /Guardian Console/i });
    expect(nav).toHaveTextContent(/Connected family/i);
    expect(nav).toHaveTextContent(/Safety alerts/i);
  });

  it('omits /ui-preview from Footer when VITE_ENABLE_UI_PREVIEW=false', async () => {
    vi.stubEnv('VITE_ENABLE_UI_PREVIEW', 'false');
    vi.resetModules();
    const { PublicLayout } = await import('@/components/layout/PublicLayout');
    const { AuthProvider: FreshAuthProvider } = await import(
      '@/features/auth/context/AuthContext'
    );

    render(
      <AccessibilityProvider>
        <FreshAuthProvider>
          <MemoryRouter initialEntries={['/']}>
            <PublicLayout>
              <div>Content</div>
            </PublicLayout>
          </MemoryRouter>
        </FreshAuthProvider>
      </AccessibilityProvider>,
    );

    expect(screen.queryByRole('link', { name: /UI preview/i })).not.toBeInTheDocument();
  });
});
