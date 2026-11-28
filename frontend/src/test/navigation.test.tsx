import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { changeAppLanguage } from '@/i18n';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { AccessibilitySettingsPage } from '@/features/accessibility/pages/AccessibilitySettingsPage';

describe('Navigation & Header Shell', () => {
  beforeEach(async () => {
    await changeAppLanguage('en-IN');
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it('renders skip-to-content link and primary navigation links', () => {
    render(
      <AccessibilityProvider>
        <MemoryRouter initialEntries={['/settings/accessibility']}>
          <AccessibilitySettingsPage />
        </MemoryRouter>
      </AccessibilityProvider>,
    );

    expect(screen.getByRole('link', { name: /Skip to main content/i })).toHaveAttribute(
      'href',
      '#main-content',
    );
    expect(screen.getByRole('navigation', { name: /Primary navigation/i })).toBeInTheDocument();
  });

  it('opens and closes the mobile navigation drawer', async () => {
    render(
      <AccessibilityProvider>
        <MemoryRouter initialEntries={['/settings/accessibility']}>
          <AccessibilitySettingsPage />
        </MemoryRouter>
      </AccessibilityProvider>,
    );

    await userEvent.click(screen.getByRole('button', { name: /Open navigation menu/i }));
    expect(screen.getByRole('dialog', { name: /Primary navigation/i })).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /Close navigation menu/i }));
    expect(screen.queryByRole('dialog', { name: /Primary navigation/i })).not.toBeInTheDocument();
  });

  it('omits /ui-preview from Header and Footer when VITE_ENABLE_UI_PREVIEW=false', async () => {
    vi.stubEnv('VITE_ENABLE_UI_PREVIEW', 'false');
    vi.resetModules();
    const { PublicLayout } = await import('@/components/layout/PublicLayout');

    render(
      <AccessibilityProvider>
        <MemoryRouter initialEntries={['/']}>
          <PublicLayout>
            <div>Content</div>
          </PublicLayout>
        </MemoryRouter>
      </AccessibilityProvider>,
    );

    expect(screen.queryByRole('link', { name: /UI preview/i })).not.toBeInTheDocument();
  });
});
