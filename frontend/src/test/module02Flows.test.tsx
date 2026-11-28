import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { AuthProvider } from '@/features/auth/context/AuthContext';
import { LoginPage } from '@/features/auth/pages/LoginPage';
import { RegisterPage } from '@/features/auth/pages/RegisterPage';
import { TrustedContactsPage } from '@/features/contacts/pages/TrustedContactsPage';
import { ElderFamilyPage } from '@/features/family/pages/ElderFamilyPage';
import { PrivacySettingsPage } from '@/features/privacy/pages/PrivacySettingsPage';
import { apiPost, clearCsrfToken } from '@/services/apiClient';

function jsonResponse(data: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: () => 'application/json' },
    json: () => Promise.resolve(data),
  } as unknown as Response;
}

describe('Module 02 Frontend Flows', () => {
  beforeEach(() => {
    clearCsrfToken();
    vi.stubGlobal('fetch', vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('injects credentials:include and X-CSRF-Token on mutating API calls', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(jsonResponse({ csrf_token: 'csrf-test-123' }))
      .mockResolvedValueOnce(jsonResponse({ invite_id: '1', code: 'RUKO-ABCD-EFGH' }, 201));

    const res = await apiPost('/guardians/invites');
    expect(res.ok).toBe(true);
    expect(fetch).toHaveBeenCalledTimes(2);

    const calls = vi.mocked(fetch).mock.calls as [string, RequestInit | undefined][];
    const postInit = calls[1]?.[1];
    expect(postInit?.credentials).toBe('include');
    expect((postInit?.headers as Record<string, string>)['X-CSRF-Token']).toBe('csrf-test-123');
  });

  it('validates 15-character passphrase policy on RegisterPage', async () => {
    vi.mocked(fetch).mockResolvedValue(
      jsonResponse({ error: { code: 'UNAUTHORIZED', message: 'Not signed in' } }, 401),
    );

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/register']}>
            <Routes>
              <Route path="/register" element={<RegisterPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Create account/i })).toBeInTheDocument();
    });

    await userEvent.type(screen.getByLabelText(/Full name/i), 'Asha Devi');
    await userEvent.type(screen.getByLabelText(/Username/i), 'asha.devi');
    await userEvent.type(screen.getByLabelText(/Passphrase/i), 'short');
    await userEvent.click(screen.getByRole('button', { name: /Create account/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/at least 15 characters/i);
  });

  it('renders login error banner on invalid credentials', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(
        jsonResponse({ error: { code: 'UNAUTHORIZED', message: 'Not signed in' } }, 401),
      )
      .mockResolvedValueOnce(
        jsonResponse(
          { error: { code: 'INVALID_CREDENTIALS', message: 'Invalid username or password.' } },
          401,
        ),
      );

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/login']}>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Sign in/i })).toBeInTheDocument();
    });

    await userEvent.type(screen.getByLabelText(/Username/i), 'asha.devi');
    await userEvent.type(screen.getByLabelText(/Passphrase/i), 'wrong passphrase long enough');
    await userEvent.click(screen.getByRole('button', { name: /Sign in/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Invalid username or password/i);
  });

  it('renders masked trusted contacts and spoofing reminder', async () => {
    vi.mocked(fetch).mockImplementation((input) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.endsWith('/auth/me')) {
        return Promise.resolve(
          jsonResponse({
            id: 'u1',
            username: 'asha.devi',
            display_name: 'Asha Devi',
            role: 'elder',
            preferred_locale: 'en-IN',
            is_active: true,
            created_at: '2026-11-28T00:00:00Z',
          }),
        );
      }
      if (url.endsWith('/auth/csrf')) {
        return Promise.resolve(jsonResponse({ csrf_token: 'csrf-1' }));
      }
      if (url.endsWith('/trusted-contacts')) {
        return Promise.resolve(
          jsonResponse({
            contacts: [
              {
                id: 'c1',
                display_name: 'Meera',
                relationship: 'Daughter',
                phone_last_four: '3210',
                masked_phone: '••••••3210',
                is_active: true,
                created_at: '2026-11-28T00:00:00Z',
                updated_at: '2026-11-28T00:00:00Z',
              },
            ],
          }),
        );
      }
      return Promise.resolve(jsonResponse({}));
    });

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/protect/contacts']}>
            <Routes>
              <Route path="/protect/contacts" element={<TrustedContactsPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    expect(await screen.findByText('Meera')).toBeInTheDocument();
    expect(screen.getByText('••••••3210')).toBeInTheDocument();
    expect(screen.getByText(/caller ID can be spoofed/i)).toBeInTheDocument();
  });

  it('renders ElderFamilyPage pairing code generation', async () => {
    vi.mocked(fetch).mockImplementation((input, init) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      const method = init?.method ?? 'GET';
      if (url.endsWith('/auth/me')) {
        return Promise.resolve(
          jsonResponse({
            id: 'u1',
            username: 'asha.devi',
            display_name: 'Asha Devi',
            role: 'elder',
            preferred_locale: 'en-IN',
            is_active: true,
            created_at: '2026-11-28T00:00:00Z',
          }),
        );
      }
      if (url.endsWith('/auth/csrf')) {
        return Promise.resolve(jsonResponse({ csrf_token: 'csrf-1' }));
      }
      if (url.endsWith('/guardians/invites') && method === 'POST') {
        return Promise.resolve(
          jsonResponse(
            {
              invite_id: 'inv-1',
              code: 'RUKO-7K9M-2P4Q',
              status: 'active',
              expires_at: '2026-11-28T00:10:00Z',
              created_at: '2026-11-28T00:00:00Z',
            },
            201,
          ),
        );
      }
      if (url.endsWith('/guardians/invites') && method === 'GET') {
        return Promise.resolve(jsonResponse({ invites: [] }));
      }
      if (url.endsWith('/guardians/links')) {
        return Promise.resolve(jsonResponse({ links: [] }));
      }
      return Promise.resolve(jsonResponse({}));
    });

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/protect/family']}>
            <Routes>
              <Route path="/protect/family" element={<ElderFamilyPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    await userEvent.click(await screen.findByRole('button', { name: /Generate pairing code/i }));
    expect(await screen.findByTestId('pairing-invite-code')).toHaveTextContent('RUKO-7K9M-2P4Q');
  });

  it('renders PrivacySettingsPage default-off consent switches', async () => {
    vi.mocked(fetch).mockImplementation((input) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.endsWith('/auth/me')) {
        return Promise.resolve(
          jsonResponse({
            id: 'u1',
            username: 'asha.devi',
            display_name: 'Asha Devi',
            role: 'elder',
            preferred_locale: 'en-IN',
            is_active: true,
            created_at: '2026-11-28T00:00:00Z',
          }),
        );
      }
      if (url.endsWith('/auth/csrf')) {
        return Promise.resolve(jsonResponse({ csrf_token: 'csrf-1' }));
      }
      if (url.endsWith('/consents')) {
        return Promise.resolve(
          jsonResponse({
            consents: [
              {
                scope: 'protection_monitoring',
                granted: false,
                policy_version: 'prototype-v1',
                updated_at: null,
              },
            ],
          }),
        );
      }
      return Promise.resolve(jsonResponse({ history: [] }));
    });

    render(
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/settings/privacy']}>
            <Routes>
              <Route path="/settings/privacy" element={<PrivacySettingsPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>,
    );

    const toggle = await screen.findByRole('switch', {
      name: /Protection session monitoring readiness/i,
    });
    expect(toggle).toHaveAttribute('aria-checked', 'false');
  });
});
