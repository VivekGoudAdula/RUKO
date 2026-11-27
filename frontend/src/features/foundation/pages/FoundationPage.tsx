/**
 * RUKO Frontend — Foundation landing page.
 *
 * The minimal, honest foundation screen for Module 00.
 * Does NOT contain fabricated metrics, active protection claims,
 * or fake product dashboards.
 */

import type { ReactElement } from 'react';
import { Shield } from 'lucide-react';
import { Link } from 'react-router-dom';
import { APP_NAME, APP_TAGLINE, APP_VERSION } from '@/config/appConfig';
import { useBackendStatus } from '@/hooks/useBackendStatus';
import { BackendStatusBadge } from '../components/BackendStatusBadge';

export function FoundationPage(): ReactElement {
  const { status, health, errorMessage, refresh } = useBackendStatus();

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Main content */}
      <main className="flex-1 flex flex-col items-center justify-center px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl w-full text-center space-y-8">

          {/* Brand identity */}
          <div className="flex flex-col items-center space-y-4">
            <div
              className="w-20 h-20 rounded-2xl flex items-center justify-center shadow-md"
              style={{ backgroundColor: '#087F6D' }}
              aria-hidden="true"
            >
              <Shield className="w-10 h-10 text-white" strokeWidth={1.5} />
            </div>

            <div>
              <h1
                className="text-5xl font-bold tracking-tight"
                style={{ color: '#124C43' }}
              >
                {APP_NAME}
              </h1>
              <p
                className="mt-2 text-lg font-medium"
                style={{ color: '#087F6D' }}
              >
                {APP_TAGLINE}
              </p>
            </div>
          </div>

          {/* Tagline */}
          <div className="space-y-3">
            <h2
              className="text-2xl font-semibold"
              style={{ color: '#172B36' }}
            >
              Protection begins with a voice.
            </h2>
            <p
              className="text-base leading-relaxed mx-auto max-w-xl"
              style={{ color: '#526471' }}
            >
              RUKO is being built to help protect elderly Indians from coercive
              phone scams through intelligent voice intervention and
              trusted-family support.
            </p>
          </div>

          {/* Honest status badge */}
          <div
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium border"
            style={{
              backgroundColor: '#F8FAFC',
              borderColor: '#E2E8F0',
              color: '#526471',
            }}
            role="status"
            aria-label="Development stage"
          >
            <span
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: '#B45309' }}
              aria-hidden="true"
            />
            Development prototype — Foundation module
          </div>

          {/* Backend connection */}
          <div
            className="rounded-xl border p-5 text-left space-y-3"
            style={{ borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' }}
          >
            <div className="flex items-center justify-between flex-wrap gap-2">
              <h3
                className="text-sm font-semibold uppercase tracking-wide"
                style={{ color: '#526471' }}
              >
                Backend Connection
              </h3>
              <BackendStatusBadge
                status={status}
                onRefresh={refresh}
              />
            </div>

            {status === 'connected' && health && (
              <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
                <dt style={{ color: '#526471' }}>Version</dt>
                <dd className="font-medium" style={{ color: '#172B36' }}>
                  {health.version}
                </dd>
                <dt style={{ color: '#526471' }}>Mode</dt>
                <dd className="font-medium" style={{ color: '#172B36' }}>
                  {health.mode}
                </dd>
                <dt style={{ color: '#526471' }}>Status</dt>
                <dd className="font-medium" style={{ color: '#15803D' }}>
                  {health.status}
                </dd>
              </dl>
            )}

            {status === 'error' && (
              <p className="text-sm" style={{ color: '#DC2626' }}>
                {errorMessage ?? 'Unable to reach the backend.'}
              </p>
            )}

            {status === 'loading' && (
              <p className="text-sm" style={{ color: '#526471' }}>
                Connecting to backend…
              </p>
            )}
          </div>

          {/* Navigate to system diagnostics */}
          <Link
            to="/system"
            className="inline-flex items-center justify-center gap-2 rounded-lg px-6 py-3 text-base font-medium text-white transition-opacity hover:opacity-90 focus-visible:ring-2 focus-visible:ring-offset-2"
            style={{ backgroundColor: '#087F6D' }}
          >
            View system diagnostics
          </Link>
        </div>
      </main>

      {/* Footer */}
      <footer
        className="border-t py-6 text-center text-sm"
        style={{ borderColor: '#E2E8F0', color: '#526471' }}
      >
        <p>
          RUKO v{APP_VERSION} &mdash; Scaler × Wispr Hackathon 2026 &mdash;
          Engineering foundation in progress.
        </p>
      </footer>
    </div>
  );
}
