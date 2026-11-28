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

/**
 * Guardian overview dashboard showing linked elders, granted permissions,
 * and authorized protection sessions.
 */
export function GuardianDashboardPage(): ReactElement {
  const { t } = useTranslation('family');
  const { t: ts } = useTranslation('sessions');

  const [links, setLinks] = useState<GuardianLink[]>([]);
  const [sessions, setSessions] = useState<ProtectionSession[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    const [linksRes, sessionsRes] = await Promise.all([
      apiGet<{ links: GuardianLink[] }>('/guardians/links'),
      apiGet<{ sessions: ProtectionSession[] }>('/sessions'),
    ]);
    if (linksRes.ok && Array.isArray(linksRes.data.links)) {
      setLinks(linksRes.data.links);
    } else if (!linksRes.ok) {
      setError(linksRes.error);
    }
    if (sessionsRes.ok && Array.isArray(sessionsRes.data.sessions)) {
      setSessions(sessionsRes.data.sessions);
    }
  }, []);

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
        <p className="text-sm text-text-secondary">{t('guardian.connectPrompt')}</p>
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
                    {link.permissions.can_view_status && (
                      <Badge variant="neutral">{t('permissions.can_view_status.label')}</Badge>
                    )}
                    {link.permissions.can_receive_alerts && (
                      <Badge variant="neutral">{t('permissions.can_receive_alerts.label')}</Badge>
                    )}
                    {link.permissions.can_join_live_session && (
                      <Badge variant="neutral">{t('permissions.can_join_live_session.label')}</Badge>
                    )}
                    {link.permissions.can_view_incident_summary && (
                      <Badge variant="neutral">
                        {t('permissions.can_view_incident_summary.label')}
                      </Badge>
                    )}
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
