/**
 * RUKO Frontend — Tests for the foundation landing page.
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { FoundationPage } from '@/features/foundation/pages/FoundationPage';

// Mock the system service so tests do not make real network requests.
vi.mock('@/services/systemService', () => ({
  getHealth: vi.fn(),
  getCapabilities: vi.fn(),
}));

import { getHealth } from '@/services/systemService';
const mockGetHealth = vi.mocked(getHealth);

function renderPage() {
  return render(
    <MemoryRouter>
      <FoundationPage />
    </MemoryRouter>
  );
}

describe('FoundationPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders the RUKO wordmark', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Network error.' });
    renderPage();
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('RUKO');
  });

  it('displays the application tagline', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Network error.' });
    renderPage();
    expect(screen.getByText(/Real-time Voice Defence for Bharat/i)).toBeInTheDocument();
  });

  it('shows foundation-stage status', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Network error.' });
    renderPage();
    expect(screen.getByText(/Development prototype/i)).toBeInTheDocument();
  });

  it('shows loading state while fetching backend', () => {
    // Never resolves during this test.
    mockGetHealth.mockReturnValue(new Promise(() => undefined));
    renderPage();
    expect(screen.getByText(/Connecting to backend/i)).toBeInTheDocument();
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
    renderPage();
    await waitFor(() => {
      expect(screen.getByText('healthy')).toBeInTheDocument();
    });
  });

  it('shows error state when backend request fails', async () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'Connection refused.' });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText(/Connection refused/i)).toBeInTheDocument();
    });
  });

  it('contains a link to the system diagnostics page', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'err' });
    renderPage();
    const link = screen.getByRole('link', { name: /system diagnostics/i });
    expect(link).toHaveAttribute('href', '/system');
  });

  it('calls refresh when refresh button is clicked', async () => {
    mockGetHealth
      .mockResolvedValueOnce({ ok: false, error: 'err' })
      .mockResolvedValueOnce({ ok: false, error: 'err' });

    renderPage();
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /refresh/i })).toBeInTheDocument();
    });

    const refreshBtn = screen.getByRole('button', { name: /refresh/i });
    await userEvent.click(refreshBtn);

    expect(mockGetHealth).toHaveBeenCalledTimes(2);
  });

  it('does not display fabricated metrics', () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'err' });
    renderPage();
    const text = document.body.textContent;
    expect(text).not.toMatch(/protected users/i);
    expect(text).not.toMatch(/accuracy/i);
    expect(text).not.toMatch(/active guardian/i);
  });
});
