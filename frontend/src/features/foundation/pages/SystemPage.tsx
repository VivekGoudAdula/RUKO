/**
 * RUKO Frontend — System diagnostics page (/system).
 *
 * Displays real responses from the backend.
 * Future capabilities are shown as not_implemented — never as operational.
 */

import { useCallback, useEffect, useRef, useState, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import { APP_VERSION } from '@/config/appConfig';
import { getCapabilities, getHealth } from '@/services/systemService';
import type { CapabilitiesResponse, HealthResponse } from '@/types/api';
import { CapabilityStatusBadge } from '../components/CapabilityStatusBadge';

export function SystemPage(): ReactElement {
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [capsData, setCapsData] = useState<CapabilitiesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<Date | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const load = useCallback(() => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);

    void (async () => {
      const [healthResult, capsResult] = await Promise.all([
        getHealth(controller.signal),
        getCapabilities(controller.signal),
      ]);

      if (controller.signal.aborted) return;

      if (healthResult.ok && capsResult.ok) {
        setHealthData(healthResult.data);
        setCapsData(capsResult.data);
        setError(null);
      } else {
        const msg = healthResult.ok ? '' : healthResult.error;
        const msg2 = capsResult.ok ? '' : capsResult.error;
        setError(msg || msg2 || 'Failed to load system data.');
      }
      setLastChecked(new Date());
      setLoading(false);
    })();

    return () => { controller.abort(); };
  }, []);

  useEffect(() => {
    const cleanup = load();
    return () => { cleanup(); abortRef.current?.abort(); };
  }, [load]);

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header
        className="border-b px-4 py-4 flex items-center gap-4"
        style={{ borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' }}
      >
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium hover:opacity-70 transition-opacity"
          style={{ color: '#087F6D' }}
          aria-label="Back to home"
        >
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          Back
        </Link>
        <h1 className="text-lg font-semibold" style={{ color: '#172B36' }}>
          System Diagnostics
        </h1>
      </header>

      <main className="max-w-3xl mx-auto px-4 py-8 space-y-6">
        {/* Refresh control */}
        <div className="flex items-center justify-between">
          <p className="text-sm" style={{ color: '#526471' }}>
            {lastChecked
              ? `Last checked: ${lastChecked.toLocaleTimeString()}`
              : 'Loading…'}
          </p>
          <button
            onClick={load}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium border transition-opacity hover:opacity-80 disabled:opacity-50"
            style={{ borderColor: '#E2E8F0', color: '#087F6D' }}
            aria-label="Refresh diagnostics"
          >
            <RefreshCw className="w-4 h-4" aria-hidden="true" />
            Refresh
          </button>
        </div>

        {/* Error state */}
        {error && (
          <div
            className="rounded-xl border p-5"
            style={{ borderColor: '#DC2626', backgroundColor: '#FEF2F2' }}
            role="alert"
          >
            <p className="font-semibold mb-1" style={{ color: '#DC2626' }}>
              Backend unavailable
            </p>
            <p className="text-sm" style={{ color: '#526471' }}>
              {error}
            </p>
            <p className="text-sm mt-2" style={{ color: '#526471' }}>
              Ensure the backend is running on port 8000 (dev) or 3000 (Docker).
            </p>
          </div>
        )}

        {/* Health summary */}
        {healthData && (
          <section
            className="rounded-xl border p-6 space-y-4"
            style={{ borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' }}
            aria-labelledby="health-heading"
          >
            <h2
              id="health-heading"
              className="text-base font-semibold"
              style={{ color: '#172B36' }}
            >
              Backend Health
            </h2>
            <dl className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              {[
                { label: 'Status', value: healthData.status },
                { label: 'Service', value: healthData.service },
                { label: 'Version', value: healthData.version },
                { label: 'Mode', value: healthData.mode },
                {
                  label: 'Timestamp',
                  value: new Date(healthData.timestamp).toLocaleString(),
                },
                { label: 'Frontend', value: `v${APP_VERSION}` },
              ].map(({ label, value }) => (
                <div key={label}>
                  <dt className="text-xs font-medium uppercase tracking-wide" style={{ color: '#526471' }}>
                    {label}
                  </dt>
                  <dd className="mt-0.5 text-sm font-medium" style={{ color: '#172B36' }}>
                    {value}
                  </dd>
                </div>
              ))}
            </dl>
          </section>
        )}

        {/* Capabilities */}
        {capsData && (
          <section
            className="rounded-xl border p-6 space-y-4"
            style={{ borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' }}
            aria-labelledby="caps-heading"
          >
            <h2
              id="caps-heading"
              className="text-base font-semibold"
              style={{ color: '#172B36' }}
            >
              Capability Registry
            </h2>
            <ul className="space-y-3" role="list">
              {capsData.capabilities.map((cap) => (
                <li
                  key={cap.id}
                  className="flex items-start justify-between gap-4 py-2 border-b last:border-b-0"
                  style={{ borderColor: '#E2E8F0' }}
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate" style={{ color: '#172B36' }}>
                      {cap.name}
                    </p>
                    {cap.reason && (
                      <p className="text-xs mt-0.5 truncate" style={{ color: '#526471' }}>
                        {cap.reason}
                      </p>
                    )}
                  </div>
                  <CapabilityStatusBadge status={cap.status} />
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* Loading skeleton */}
        {loading && !error && (
          <div className="space-y-4" aria-label="Loading diagnostics" role="status">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="rounded-xl border p-6 animate-pulse"
                style={{ borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' }}
              >
                <div className="h-4 rounded w-1/3 mb-4" style={{ backgroundColor: '#E2E8F0' }} />
                <div className="space-y-2">
                  <div className="h-3 rounded w-full" style={{ backgroundColor: '#E2E8F0' }} />
                  <div className="h-3 rounded w-5/6" style={{ backgroundColor: '#E2E8F0' }} />
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
