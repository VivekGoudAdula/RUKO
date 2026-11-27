/**
 * RUKO Frontend — Tests for the API client.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { apiGet } from '@/services/apiClient';

describe('apiGet', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('returns ok:true with parsed data on success', async () => {
    const mockResponse = {
      ok: true,
      status: 200,
      headers: { get: () => 'application/json' },
      json: () => Promise.resolve({ status: 'healthy' }),
    };
    vi.mocked(fetch).mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiGet<{ status: string }>('/health');

    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.data.status).toBe('healthy');
    }
  });

  it('returns ok:false with error message on HTTP error', async () => {
    const mockResponse = {
      ok: false,
      status: 404,
      headers: { get: () => 'application/json' },
      json: () => Promise.resolve({
        error: { code: 'NOT_FOUND', message: 'Not found.', details: [], request_id: null },
      }),
    };
    vi.mocked(fetch).mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiGet('/nonexistent');

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.error).toContain('Not found');
    }
  });

  it('returns ok:false on network error', async () => {
    vi.mocked(fetch).mockRejectedValue(new TypeError('Failed to fetch'));

    const result = await apiGet('/health');

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.error).toBeTruthy();
    }
  });

  it('returns ok:false on invalid JSON response', async () => {
    const mockResponse = {
      ok: true,
      status: 200,
      headers: { get: () => 'application/json' },
      json: () => Promise.reject(new SyntaxError('Unexpected token')),
    };
    vi.mocked(fetch).mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiGet('/health');

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.error).toMatch(/invalid JSON/i);
    }
  });

  it('returns ok:false on non-JSON content type', async () => {
    const mockResponse = {
      ok: true,
      status: 200,
      headers: { get: () => 'text/html' },
      text: () => Promise.resolve('<html>Not found</html>'),
    };
    vi.mocked(fetch).mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiGet('/health');

    expect(result.ok).toBe(false);
  });
});
