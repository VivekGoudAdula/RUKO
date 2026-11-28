import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { Link2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { GuardianLayout } from '@/components/layout/GuardianLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { apiDelete, apiGet } from '@/services/apiClient';
import type { GuardianLink, ProtectionSession } from '@/types/api';
import { acknowledgeAlert, fetchGuardianAlerts } from '../api/guardianApi';
import { GuardianAlertCard } from '../components/GuardianAlertCard';
import { useGuardianSocket } from '../hooks/useGuardianSocket';
import type { GuardianAlert } from '../types/guardian';

/**
 * Guardian overview dashboard showing linked elders, granted permissions,
 * and authorized protection sessions.
 */
export function GuardianDashboardPage(): ReactElement {
  const { t } = useTranslation('family');
  const { t: ts } = useTranslation('sessions');
  const { t: tg } = useTranslation('guardian');

  const [links, setLinks] = useState<GuardianLink[]>([]);
  const [sessions, setSessions] = useState<ProtectionSession[]>([]);
  const [alerts, setAlerts] = useState<GuardianAlert[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    const [linksRes, sessionsRes, alertsRes] = await Promise.all([
      apiGet<{ links: GuardianLink[] }>('/guardians/links'),
      apiGet<{ sessions: ProtectionSession[] }>('/sessions'),
      fetchGuardianAlerts(),
    ]);
    if (linksRes.ok && Array.isArray(linksRes.data.links)) {
      setLinks(linksRes.data.links);
    } else if (!linksRes.ok) {
      setError(linksRes.error);
    }
    if (sessionsRes.ok && Array.isArray(sessionsRes.data.sessions)) {
      setSessions(sessionsRes.data.sessions);
    }
    if (alertsRes.ok && Array.isArray(alertsRes.data)) {
      setAlerts(alertsRes.data);
    }
  }, []);

  const { connected: wsConnected } = useGuardianSocket({
    enabled: true,
    onAlertReceived: () => {
      void loadDashboard();
    },
    onAlertCancelled: () => {
      void loadDashboard();
    },
    onSafetyCheckResponded: () => {
      void loadDashboard();
    },
  });

  const handleAcknowledge = async (alertId: string): Promise<void> => {
    setError(null);
    const res = await acknowledgeAlert(alertId);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadDashboard();
  };

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleDisconnect = async (linkId: string): Promise<void> => {
    setError(null);
    const res = await apiDelete<GuardianLink>(`/guardians/links/${linkId}`);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadDashboard();
  };

  return (
    <GuardianLayout title={t('guardian.dashboardTitle')} subtitle={t('guardian.dashboardSubtitle')}>
      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-sm text-text-secondary">{t('guardian.connectPrompt')}</p>
          <Badge variant={wsConnected ? 'success' : 'warning'}>
            {wsConnected ? tg('dashboard.wsConnected') : tg('dashboard.wsReconnecting')}
          </Badge>
        </div>
        <Link
          to="/guardian/connect"
          className="min-h-[44px] inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-semibold text-text-inverse hover:bg-primary-hover"
        >
          <Link2 className="w-4 h-4" aria-hidden="true" />
          <span>{t('guardian.connectButton')}</span>
        </Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle as="h2">{tg('dashboard.activeAlertsTitle')}</CardTitle>
          <CardDescription>{tg('dashboard.activeAlertsSubtitle')}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {alerts.length === 0 ? (
            <p className="text-sm text-text-secondary">{tg('dashboard.noAlerts')}</p>
          ) : (
            alerts.map((alert) => (
              <GuardianAlertCard
                key={alert.alert_id}
                alert={alert}
                onAcknowledge={(id) => {
                  void handleAcknowledge(id);
                }}
              />
            ))
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle as="h2">{t('guardian.linkedEldersTitle')}</CardTitle>
          <CardDescription>{t('guardian.linkedEldersDescription')}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {links.length === 0 ? (
            <p className="text-sm text-text-secondary">{t('guardian.noLinks')}</p>
          ) : (
            links.map((link) => (
              <div
                key={link.id}
                className="rounded-lg border border-border p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-text-primary">
                      {link.elder_display_name} (@{link.elder_username})
                    </span>
                    <Badge variant={link.status === 'active' ? 'success' : 'warning'}>
                      {t(`status.${link.status}`)}
                    </Badge>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {link.permissions.map((perm) => (
                      <Badge key={perm} variant="neutral">
                        {t(`permissions.${perm}.label`)}
                      </Badge>
                    ))}
                  </div>
                </div>

                {(link.status === 'active' || link.status === 'pending') && (
                  <Button
                    type="button"
                    variant="destructive"
                    size="sm"
                    onClick={() => {
                      void handleDisconnect(link.id);
                    }}
                  >
                    {t('elder.connected.disconnect')}
                  </Button>
                )}
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle as="h2">{t('guardian.sessionsTitle')}</CardTitle>
          <CardDescription>{t('guardian.sessionsDescription')}</CardDescription>
        </CardHeader>
        <CardContent>
          {sessions.length === 0 ? (
            <p className="text-sm text-text-secondary">{t('guardian.noSessions')}</p>
          ) : (
            <ul className="space-y-2.5">
              {sessions.map((session) => (
                <li
                  key={session.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-3.5 py-2.5 text-sm"
                >
                  <div>
                    <p className="font-medium text-text-primary">
                      {session.owner_display_name} · {ts(`status.${session.status}`)}
                    </p>
                    <p className="text-xs text-text-muted">
                      {new Date(session.created_at).toLocaleString()}
                    </p>
                  </div>
                  <Link
                    to={`/protect/sessions/${session.id}`}
                    className="min-h-[44px] inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-primary-strong hover:bg-primary-soft"
                  >
                    {t('guardian.viewSession')}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </GuardianLayout>
  );
}
