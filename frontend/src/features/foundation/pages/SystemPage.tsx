import { useCallback, useEffect, useRef, useState, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, RefreshCw, ServerOff } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { APP_VERSION } from '@/config/appConfig';
import { getCapabilities, getHealth } from '@/services/systemService';
import type { CapabilitiesResponse, CapabilityStatus, HealthResponse } from '@/types/api';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/feedback/EmptyState';
import { ErrorState } from '@/components/feedback/ErrorState';
import { StatusIndicator } from '@/components/safety/StatusIndicator';

const STATUS_KEY_MAP: Record<CapabilityStatus, string> = {
  available: 'status.available',
  disabled: 'status.disabled',
  unavailable: 'status.unavailable',
  not_configured: 'status.notConfigured',
  not_implemented: 'status.notImplemented',
  initializing: 'status.initializing',
  degraded: 'status.degraded',
};

/**
 * System diagnostics page (/system) refactored to use the Module 01 design system
 * and localization while preserving real backend health and capability checks.
 */
export function SystemPage(): ReactElement {
  const { t } = useTranslation('system');
  const { t: tCommon } = useTranslation('common');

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

      if (healthResult.ok) {
        setHealthData(healthResult.data);
      } else {
        setHealthData(null);
      }

      if (capsResult.ok) {
        setCapsData(capsResult.data);
      } else {
        setCapsData(null);
      }

      if (healthResult.ok && capsResult.ok) {
        setError(null);
      } else {
        const msg = healthResult.ok ? '' : healthResult.error;
        const msg2 = capsResult.ok ? '' : capsResult.error;
        setError(msg || msg2 || t('unavailableTitle'));
      }

      setLastChecked(new Date());
      setLoading(false);
    })();

    return () => {
      controller.abort();
    };
  }, [t]);

  useEffect(() => {
    const cleanup = load();
    return () => {
      cleanup();
      abortRef.current?.abort();
    };
  }, [load]);

  return (
    <PublicLayout>
      <PageContainer size="default" className="py-10 space-y-6">
        <PageHeader
          title={t('title')}
          description={t('subtitle')}
          breadcrumb={
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
            >
              <ArrowLeft className="w-4 h-4" aria-hidden="true" />
              {tCommon('actions.backHome')}
            </Link>
          }
          actions={
            <Button
              variant="outline"
              onClick={load}
              loading={loading}
              loadingText={tCommon('status.loading')}
              leftIcon={<RefreshCw className="w-4 h-4" />}
              aria-label="Refresh diagnostics"
            >
              {tCommon('actions.refresh')}
            </Button>
          }
        />

        <p className="text-sm text-text-secondary">
          {lastChecked
            ? t('lastChecked', { time: lastChecked.toLocaleTimeString() })
            : tCommon('status.loading')}
        </p>

        {error && (
          <ErrorState
            title={t('unavailableTitle')}
            description={`${error} ${t('unavailableHint')}`}
            onRetry={load}
            retryLabel={tCommon('actions.retry')}
          />
        )}

        {healthData && (
          <Card>
            <CardHeader>
              <CardTitle>{t('healthHeading')}</CardTitle>
            </CardHeader>
            <CardContent>
              <dl className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                {[
                  { label: t('fields.status'), value: healthData.status },
                  { label: t('fields.service'), value: healthData.service },
                  { label: t('fields.version'), value: healthData.version },
                  { label: t('fields.mode'), value: healthData.mode },
                  {
                    label: t('fields.timestamp'),
                    value: new Date(healthData.timestamp).toLocaleString(),
                  },
                  { label: t('fields.frontend'), value: `v${APP_VERSION}` },
                ].map(({ label, value }) => (
                  <div key={label}>
                    <dt className="text-xs font-medium uppercase tracking-wide text-text-muted">
                      {label}
                    </dt>
                    <dd className="mt-0.5 text-sm font-semibold text-text-primary">
                      {value}
                    </dd>
                  </div>
                ))}
              </dl>
            </CardContent>
          </Card>
        )}

        {capsData && (
          <Card>
            <CardHeader>
              <CardTitle>{t('capabilitiesHeading')}</CardTitle>
            </CardHeader>
            <CardContent>
              {capsData.capabilities.length === 0 ? (
                <EmptyState
                  icon={<ServerOff className="w-5 h-5" />}
                  title={t('capabilitiesHeading')}
                  description={t('emptyCapabilities')}
                />
              ) : (
                <ul className="divide-y divide-border" role="list">
                  {capsData.capabilities.map((cap) => (
                    <li
                      key={cap.id}
                      className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-3.5"
                    >
                      <div className="min-w-0 space-y-0.5">
                        <p className="text-sm font-semibold text-text-primary">
                          {cap.name}
                        </p>
                        {cap.reason && (
                          <p className="text-xs text-text-secondary leading-relaxed">
                            {cap.reason}
                          </p>
                        )}
                      </div>
                      <div className="shrink-0">
                        <StatusIndicator
                          status={cap.status}
                          labelOverride={tCommon(STATUS_KEY_MAP[cap.status])}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        )}

        {loading && !healthData && !error && (
          <div className="space-y-4" aria-label={tCommon('status.loading')} role="status">
            <Card>
              <CardContent className="p-6 space-y-3">
                <Skeleton className="h-5 w-1/3" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-4/5" />
              </CardContent>
            </Card>
          </div>
        )}
      </PageContainer>
    </PublicLayout>
  );
}
