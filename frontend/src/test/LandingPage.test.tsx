import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { LandingPage } from '@/features/landing/pages/LandingPage';

vi.mock('@/services/systemService', () => ({
  getHealth: vi.fn(),
  getCapabilities: vi.fn(),
}));

import { getHealth, getCapabilities } from '@/services/systemService';
const mockGetHealth = vi.mocked(getHealth);
const mockGetCapabilities = vi.mocked(getCapabilities);

function renderLanding() {
  return render(
    <AccessibilityProvider>
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    </AccessibilityProvider>,
  );
}

describe('LandingPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetCapabilities.mockResolvedValue({
      ok: true,
      data: {
        version: '0.1.0',
        mode: 'local',
        capabilities: [
          { id: 'backend_api', name: 'Backend API', status: 'available', required: true, reason: null },
          { id: 'speech_to_text', name: 'STT', status: 'not_implemented', required: false, reason: 'Planned' },
        ],
      },
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders the ruko. branding and hero headline', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Network error.' });
    renderLanding();
    expect(screen.getAllByText(/ruko/i).length).toBeGreaterThan(0);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      /When scams attack through voice/i,
    );
  });

  it('shows prototype-stage badge honestly', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Network error.' });
    renderLanding();
    expect(
      screen.getByText(/Development prototype — Design System & Application Shell/i),
    ).toBeInTheDocument();
  });

  it('shows connecting state while fetching backend health', () => {
    mockGetHealth.mockReturnValue(new Promise(() => undefined));
    renderLanding();
    expect(screen.getByText(/Connecting/i)).toBeInTheDocument();
  });

  it('shows connected state on successful health response', async () => {
    mockGetHealth.mockResolvedValue({
      ok: true,
      data: {
        status: 'healthy',
        service: 'ruko-api',
        version: '0.1.0',
        mode: 'local',
        timestamp: new Date().toISOString(),
      },
    });
    renderLanding();
    await waitFor(() => {
      expect(screen.getByText('Connected')).toBeInTheDocument();
    });
    expect(screen.getByText('0.1.0')).toBeInTheDocument();
  });

  it('shows error state when backend request fails', async () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Connection refused.' });
    renderLanding();
    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/Connection refused/i);
    });
  });

  it('contains functional links to /system and /settings/accessibility', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'err' });
    renderLanding();
    expect(screen.getByRole('link', { name: /View prototype status/i })).toHaveAttribute('href', '/system');
    expect(screen.getByRole('link', { name: /Open full system diagnostics/i })).toHaveAttribute('href', '/system');
    expect(screen.getAllByRole('link', { name: /Accessibility/i })[0]).toHaveAttribute('href', '/settings/accessibility');
  });

  it('calls refresh when refresh button is clicked', async () => {
    mockGetHealth
      .mockResolvedValueOnce({ ok: false, error: 'err' })
      .mockResolvedValueOnce({ ok: false, error: 'err' });

    renderLanding();
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Refresh/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole('button', { name: /Refresh/i }));
    expect(mockGetHealth).toHaveBeenCalledTimes(2);
  });

  it('does not display fabricated metrics', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'err' });
    renderLanding();
    const text = document.body.textContent;
    expect(text).not.toMatch(/protected users/i);
    expect(text).not.toMatch(/99\.\d+%/i);
  });
});
