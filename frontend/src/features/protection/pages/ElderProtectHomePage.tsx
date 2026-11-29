import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LogOut, PhoneCall, Shield, ShieldAlert, UserCheck, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { LargeActionTile } from '@/components/accessibility/LargeActionTile';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { useAuth } from '@/features/auth/context/AuthContext';
import { ComingInPhase3Section } from '@/features/phase/ComingInPhase3Section';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';
import { apiGet, apiPost } from '@/services/apiClient';
import type { ConsentState, ProtectionSession } from '@/types/api';

/**
 * Simplified elder protection home with large targets and clear navigation.
 */
export function ElderProtectHomePage(): ReactElement {
  const { t } = useTranslation('sessions');
  const { user, logout } = useAuth();
  const { features } = useProductFeatures();
  const navigate = useNavigate();

  const [sessions, setSessions] = useState<ProtectionSession[]>([]);
  const [monitoringConsent, setMonitoringConsent] = useState(false);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    const [sessionsRes, consentsRes] = await Promise.all([
      apiGet<{ sessions: ProtectionSession[] }>('/sessions'),
      apiGet<{ consents: ConsentState[] }>('/consents'),
    ]);
    if (sessionsRes.ok && Array.isArray(sessionsRes.data.sessions)) {
      setSessions(sessionsRes.data.sessions);
    }
    if (consentsRes.ok && Array.isArray(consentsRes.data.consents)) {
      const monitoring = consentsRes.data.consents.find(
        (c) => c.scope === 'protection_monitoring',
      );
      setMonitoringConsent(Boolean(monitoring?.granted));
    }
  }, []);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  const handleCreateSession = async (): Promise<void> => {
    setError(null);
    setCreating(true);
    const result = await apiPost<ProtectionSession>('/sessions', {
      preferred_locale: user?.preferred_locale ?? 'en-IN',
      monitoring_requested: monitoringConsent,
    });
    setCreating(false);

    if (!result.ok) {
      setError(result.error);
      return;
    }

    navigate(`/protect/sessions/${result.data.id}`);
  };

  const handleLogout = async (): Promise<void> => {
    await logout();
    navigate('/login');
  };

  return (
    <ElderLayout
      wide
      title={t('elderHome.title', { name: user?.display_name ?? '' })}
      backTo="/"
      backLabel={t('elderHome.backToPublic')}
    >
      <Alert variant="info" title="RUKO Core Protection">
        Listen, Understand, Warn, and Report. Start speakerphone monitoring or answer a protected
        WebRTC call directly — no family pairing required.
      </Alert>

      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-5 space-y-5">
          <Card>
            <CardHeader>
              <CardTitle as="h2" className="text-xl">{t('elderHome.sessionCardTitle')}</CardTitle>
              <CardDescription>{t('elderHome.sessionCardDescription')}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <span>{t('elderHome.monitoringConsentLabel')}:</span>
                <Badge variant={monitoringConsent ? 'success' : 'neutral'}>
                  {monitoringConsent
                    ? t('elderHome.consentGranted')
                    : t('elderHome.consentNotGranted')}
                </Badge>
                <Link
                  to="/settings/privacy"
                  className="text-primary-strong font-semibold hover:underline ml-1"
                >
                  {t('elderHome.manageConsentLink')}
                </Link>
              </div>

              <Button
                type="button"
                size="elder"
                fullWidth
                loading={creating}
                onClick={() => {
                  void handleCreateSession();
                }}
                leftIcon={<Shield className="w-5 h-5" />}
              >
                {t('elderHome.createSessionButton')}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle as="h2">{t('elderHome.recentSessionsTitle')}</CardTitle>
            </CardHeader>
            <CardContent>
              {sessions.length === 0 ? (
                <p className="text-sm text-text-secondary">{t('elderHome.noSessions')}</p>
              ) : (
                <ul className="space-y-2.5">
                  {sessions.slice(0, 4).map((item) => (
                    <li
                      key={item.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3"
                    >
                      <div>
                        <p className="font-medium text-text-primary">
                          {t(`status.${item.status}`)}
                        </p>
                        <p className="text-xs text-text-muted">
                          {new Date(item.created_at).toLocaleString()}
                        </p>
                      </div>
                      <Link
                        to={`/protect/sessions/${item.id}`}
                        className="min-h-[40px] inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-primary-strong hover:bg-primary-soft"
                      >
                        {t('elderHome.openSession')}
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-7 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <LargeActionTile
              heading={t('elderHome.tiles.speakerphone.title')}
              description={t('elderHome.tiles.speakerphone.description')}
              icon={<PhoneCall className="w-6 h-6" />}
              to="/protect/listen"
            />
            {features.guardianPairing && (
              <LargeActionTile
                heading={t('elderHome.tiles.family.title')}
                description={t('elderHome.tiles.family.description')}
                icon={<Users className="w-6 h-6" />}
                to="/protect/family"
              />
            )}
            <LargeActionTile
              heading={t('elderHome.tiles.contacts.title')}
              description={t('elderHome.tiles.contacts.description')}
              icon={<PhoneCall className="w-6 h-6" />}
              to="/protect/contacts"
            />
            <LargeActionTile
              heading={t('rescue:homeTile.title')}
              description={t('rescue:homeTile.description')}
              icon={<ShieldAlert className="w-6 h-6" />}
              to="/protect/incidents"
            />
            <LargeActionTile
              heading={t('elderHome.tiles.privacy.title')}
              description={t('elderHome.tiles.privacy.description')}
              icon={<ShieldAlert className="w-6 h-6" />}
              to="/settings/privacy"
            />
            <LargeActionTile
              heading={t('elderHome.tiles.profile.title')}
              description={t('elderHome.tiles.profile.description')}
              icon={<UserCheck className="w-6 h-6" />}
              to="/settings/profile"
            />
          </div>

          {!features.phase3Enabled && <ComingInPhase3Section />}
        </div>
      </div>
    </ElderLayout>
  );
}
