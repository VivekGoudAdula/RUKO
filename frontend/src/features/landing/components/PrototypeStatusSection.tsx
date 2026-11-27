import { useEffect, useState, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, RefreshCw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useBackendStatus } from '@/hooks/useBackendStatus';
import { getCapabilities } from '@/services/systemService';
import type { CapabilitiesResponse } from '@/types/api';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';

/**
 * Honest live backend & capability status section on the landing page.
 */
export function PrototypeStatusSection(): ReactElement {
  const { t } = useTranslation('landing');
  const { t: tCommon } = useTranslation('common');
  const { status, health, errorMessage, refresh } = useBackendStatus();
  const [caps, setCaps] = useState<CapabilitiesResponse | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    void (async () => {
      const res = await getCapabilities(controller.signal);
      if (!controller.signal.aborted && res.ok) {
        setCaps(res.data);
      }
    })();
    return () => {
      controller.abort();
    };
  }, [health]);

  const availableCount =
    caps?.capabilities.filter((c) => c.status === 'available').length ?? 0;
  const totalCount = caps?.capabilities.length ?? 0;

  return (
    <section className="py-14 sm:py-16">
      <PageContainer>
        <Card>
          <CardContent className="p-6 sm:p-8 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-3">
                <h2 className="font-display text-2xl font-bold text-text-primary">
                  {t('statusSection.heading')}
                </h2>
                {status === 'connected' && (
                  <Badge variant="success">{tCommon('status.connected')}</Badge>
                )}
                {status === 'loading' && (
                  <Badge variant="info">{tCommon('status.connecting')}</Badge>
                )}
                {status === 'error' && (
                  <Badge variant="danger">{tCommon('status.unavailable')}</Badge>
                )}
              </div>

              <p className="text-sm text-text-secondary">
                {t('statusSection.subheading')}
              </p>

              {status === 'connected' && health && (
                <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm pt-1">
                  <span>
                    <strong className="text-text-primary">{t('statusSection.versionLabel')}:</strong>{' '}
                    <span className="text-text-secondary">{health.version}</span>
                  </span>
                  <span>
                    <strong className="text-text-primary">{t('statusSection.modeLabel')}:</strong>{' '}
                    <span className="text-text-secondary">{health.mode}</span>
                  </span>
                  {caps && (
                    <span className="text-text-secondary">
                      {t('statusSection.availableCount', {
                        available: availableCount,
                        total: totalCount,
                      })}
                    </span>
                  )}
                </div>
              )}

              {status === 'error' && (
                <p role="alert" className="text-sm text-danger">
                  {errorMessage ?? tCommon('status.unavailable')}
                </p>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <Button
                variant="outline"
                onClick={refresh}
                loading={status === 'loading'}
                leftIcon={<RefreshCw className="w-4 h-4" />}
              >
                {tCommon('actions.refresh')}
              </Button>
              <Link to="/system" className="inline-flex">
                <Button rightIcon={<ArrowRight className="w-4 h-4" />}>
                  {t('statusSection.openDiagnostics')}
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </PageContainer>
    </section>
  );
}
