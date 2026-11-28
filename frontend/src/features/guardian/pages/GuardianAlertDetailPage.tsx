import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, PhoneCall, ShieldCheck } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { GuardianLayout } from '@/components/layout/GuardianLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  acknowledgeAlert,
  fetchAlertTimeline,
  fetchGuardianAlertDetail,
  requestContactElder,
  requestSafetyCheck,
} from '../api/guardianApi';
import { DeliveryStatus } from '../components/DeliveryStatus';
import { SafetyTimeline } from '../components/SafetyTimeline';
import type { GuardianAlert, TimelineEvent } from '../types/guardian';

/**
 * Guardian alert detail page (/guardian/alerts/:alertId).
 */
export function GuardianAlertDetailPage(): ReactElement {
  const { alertId } = useParams<{ alertId: string }>();
  const { t } = useTranslation('guardian');
  const [alert, setAlert] = useState<GuardianAlert | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!alertId) return;
    const [aRes, tRes] = await Promise.all([
      fetchGuardianAlertDetail(alertId),
      fetchAlertTimeline(alertId),
    ]);
    if (aRes.ok) {
      setAlert(aRes.data);
    } else {
      setError(aRes.error);
    }
    if (tRes.ok) {
      setTimeline(tRes.data);
    }
  }, [alertId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAck = async (): Promise<void> => {
    if (!alertId) return;
    setError(null);
    const res = await acknowledgeAlert(alertId);
    if (res.ok) {
      setAlert(res.data);
      setNotice(t('detail.acknowledgedNotice'));
      await load();
    } else {
      setError(res.error);
    }
  };

  const handleContact = async (): Promise<void> => {
    if (!alertId) return;
    setError(null);
    const res = await requestContactElder(alertId);
    if (res.ok) {
      setNotice(t('detail.contactRequestedNotice'));
      await load();
    } else {
      setError(res.error);
    }
  };

  const handleSafetyCheck = async (): Promise<void> => {
    if (!alertId) return;
    setError(null);
    const res = await requestSafetyCheck(alertId);
    if (res.ok) {
      setNotice(t('detail.safetyCheckSentNotice'));
      await load();
    } else {
      setError(res.error);
    }
  };

  return (
    <GuardianLayout
      title={t('detail.title')}
      {...(alert ? { subtitle: alert.elder_display_name } : {})}
    >
      <div>
        <Link
          to="/guardian"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
        >
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          <span>{t('detail.backLabel')}</span>
        </Link>
      </div>
      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}
      {notice && <Alert variant="info">{notice}</Alert>}

      {alert && (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle as="h2">{alert.elder_display_name}</CardTitle>
                <div className="flex flex-wrap gap-2">
                  <DeliveryStatus state={alert.delivery_state} />
                  <Badge variant="neutral">
                    {t(`safetyCheck.states.${alert.safety_check_state}`)}
                  </Badge>
                </div>
              </div>
              <CardDescription>{alert.summary}</CardDescription>
            </CardHeader>

            <CardContent className="space-y-4">
              {alert.signals.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {alert.signals.map((sig) => (
                    <Badge key={sig} variant="warning">
                      {sig.replace(/_/g, ' ')}
                    </Badge>
                  ))}
                </div>
              )}

              <div className="flex flex-wrap gap-3">
                {alert.delivery_state !== 'acknowledged' && (
                  <Button
                    type="button"
                    variant="primary"
                    size="lg"
                    leftIcon={<CheckCircle2 className="w-4 h-4" />}
                    onClick={() => {
                      void handleAck();
                    }}
                  >
                    {t('actions.acknowledge')}
                  </Button>
                )}
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  leftIcon={<PhoneCall className="w-4 h-4" />}
                  onClick={() => {
                    void handleContact();
                  }}
                >
                  {t('actions.contactElder')}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  leftIcon={<ShieldCheck className="w-4 h-4" />}
                  onClick={() => {
                    void handleSafetyCheck();
                  }}
                >
                  {t('actions.requestSafetyCheck')}
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle as="h3">{t('timeline.title')}</CardTitle>
            </CardHeader>
            <CardContent>
              <SafetyTimeline events={timeline} />
            </CardContent>
          </Card>
        </>
      )}
    </GuardianLayout>
  );
}
