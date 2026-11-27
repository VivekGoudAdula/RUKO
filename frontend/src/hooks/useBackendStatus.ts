/**
 * RUKO Frontend — Backend availability hook.
 *
 * Fetches health status from the backend and exposes
 * loading, success and error states. Supports manual refresh.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { getHealth } from '@/services/systemService';
import type { HealthResponse } from '@/types/api';

type BackendStatus = 'loading' | 'connected' | 'error';

interface UseBackendStatusResult {
  status: BackendStatus;
  health: HealthResponse | null;
  errorMessage: string | null;
  lastChecked: Date | null;
  refresh: () => void;
}

/**
 * Fetches /api/health and tracks connection state.
 *
 * - Cancels stale requests when the component unmounts or refresh fires.
 * - Does not retry automatically on failure.
 */
export function useBackendStatus(): UseBackendStatusResult {
  const [status, setStatus] = useState<BackendStatus>('loading');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<Date | null>(null);
  const [tick, setTick] = useState(0);
  const abortRef = useRef<AbortController | null>(null);

  const refresh = useCallback(() => {
    // Cancel any in-flight request before starting a new one.
    abortRef.current?.abort();
    setStatus('loading');
    setTick((n) => n + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    abortRef.current = controller;

    setStatus('loading');
    setErrorMessage(null);

    void (async () => {
      const result = await getHealth(controller.signal);

      if (controller.signal.aborted) return;

      if (result.ok) {
        setHealth(result.data);
        setStatus('connected');
        setLastChecked(new Date());
      } else {
        setErrorMessage(result.error);
        setStatus('error');
        setLastChecked(new Date());
      }
    })();

    return () => {
      controller.abort();
    };
  }, [tick]);

  return { status, health, errorMessage, lastChecked, refresh };
}
