import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { SystemPage } from '@/features/foundation/pages/SystemPage';

vi.mock('@/services/systemService', () => ({
  getHealth: vi.fn(),
  getCapabilities: vi.fn(),
}));

import { getHealth, getCapabilities } from '@/services/systemService';
const mockGetHealth = vi.mocked(getHealth);
const mockGetCapabilities = vi.mocked(getCapabilities);

const MOCK_HEALTH = {
  status: 'healthy',
  service: 'ruko-api',
  version: '0.1.0',
  mode: 'local',
  timestamp: '2026-11-27T15:00:00Z',
};

const MOCK_CAPABILITIES = {
  version: '0.1.0',
  mode: 'local',
  capabilities: [
    {
      id: 'backend_api',
      name: 'Backend API',
      status: 'available' as const,
      required: true,
      reason: null,
    },
    {
      id: 'speech_to_text',
      name: 'Multilingual speech recognition',
      status: 'not_implemented' as const,
      required: false,
      reason: 'Planned for Module 04.',
    },
  ],
};

function renderPage() {
  return render(
    <AccessibilityProvider>
      <MemoryRouter>
        <SystemPage />
      </MemoryRouter>
    </AccessibilityProvider>,
  );
}

describe('SystemPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders the system diagnostics heading', () => {
    mockGetHealth.mockReturnValue(new Promise(() => undefined));
    mockGetCapabilities.mockReturnValue(new Promise(() => undefined));
    renderPage();
    expect(screen.getByRole('heading', { level: 1, name: /System Diagnostics/i })).toBeInTheDocument();
  });

  it('shows backend health data on success', async () => {
    mockGetHealth.mockResolvedValue({ ok: true, data: MOCK_HEALTH });
    mockGetCapabilities.mockResolvedValue({ ok: true, data: MOCK_CAPABILITIES });

    renderPage();

    await waitFor(() => {
      expect(screen.getByText('healthy')).toBeInTheDocument();
    });
    expect(screen.getByText('0.1.0')).toBeInTheDocument();
  });

  it('shows available capability as "Available"', async () => {
    mockGetHealth.mockResolvedValue({ ok: true, data: MOCK_HEALTH });
    mockGetCapabilities.mockResolvedValue({ ok: true, data: MOCK_CAPABILITIES });

    renderPage();

    await waitFor(() => {
      expect(screen.getByText('Backend API')).toBeInTheDocument();
    });
    expect(screen.getByText('Available')).toBeInTheDocument();
  });

  it('shows not_implemented capability as "Not implemented"', async () => {
    mockGetHealth.mockResolvedValue({ ok: true, data: MOCK_HEALTH });
    mockGetCapabilities.mockResolvedValue({ ok: true, data: MOCK_CAPABILITIES });

    renderPage();

    await waitFor(() => {
      expect(screen.getByText('Multilingual speech recognition')).toBeInTheDocument();
    });
    expect(screen.getByText('Not implemented')).toBeInTheDocument();
  });

  it('shows error state when backend unavailable', async () => {
    mockGetHealth.mockResolvedValue({ ok: false, error: 'ECONNREFUSED' });
    mockGetCapabilities.mockResolvedValue({ ok: false, error: 'ECONNREFUSED' });

    renderPage();

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
  });

  it('calls refresh when button is clicked', async () => {
    mockGetHealth.mockResolvedValue({ ok: true, data: MOCK_HEALTH });
    mockGetCapabilities.mockResolvedValue({ ok: true, data: MOCK_CAPABILITIES });

    renderPage();

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /refresh/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole('button', { name: /refresh/i }));
    expect(mockGetHealth).toHaveBeenCalledTimes(2);
  });
});
