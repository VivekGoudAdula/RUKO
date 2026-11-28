import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { Copy, KeyRound, Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Switch } from '@/components/ui/Switch';
import { apiDelete, apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type { GuardianLink, GuardianPermission, PairingInvite } from '@/types/api';

const PERMISSION_KEYS: GuardianPermission[] = [
  'receive_risk_alerts',
  'view_session_status',
  'view_incident_summary',
  'acknowledge_alerts',
  'request_safety_check',
];

/**
 * Elder family & guardian pairing management page.
 * Handles invite generation, explicit approval/rejection, permission scopes, and revocation.
 */
export function ElderFamilyPage(): ReactElement {
  const { t } = useTranslation('family');

  const [invites, setInvites] = useState<PairingInvite[]>([]);
  const [links, setLinks] = useState<GuardianLink[]>([]);
  const [latestInvite, setLatestInvite] = useState<PairingInvite | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    const [invitesRes, linksRes] = await Promise.all([
      apiGet<{ invites: PairingInvite[] }>('/guardians/invites'),
      apiGet<{ links: GuardianLink[] }>('/guardians/links'),
    ]);
    if (invitesRes.ok && Array.isArray(invitesRes.data.invites)) {
      setInvites(invitesRes.data.invites);
    }
    if (linksRes.ok && Array.isArray(linksRes.data.links)) {
      setLinks(linksRes.data.links);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleGenerateInvite = async (): Promise<void> => {
    setError(null);
    setCopied(false);
    setBusy(true);
    const res = await apiPost<PairingInvite>('/guardians/invites');
    setBusy(false);

    if (!res.ok) {
      setError(res.error);
      return;
    }
    setLatestInvite(res.data);
    await loadData();
  };

  const handleRevokeInvite = async (inviteId: string): Promise<void> => {
    setError(null);
    const res = await apiDelete<PairingInvite>(`/guardians/invites/${inviteId}`);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    if (latestInvite?.invite_id === inviteId) {
      setLatestInvite(null);
    }
    await loadData();
  };

  const handleApprove = async (link: GuardianLink): Promise<void> => {
    setError(null);
    const res = await apiPost<GuardianLink>(`/guardians/links/${link.id}/approve`, {
      permissions: link.permissions,
    });
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadData();
  };

  const handleReject = async (linkId: string): Promise<void> => {
    setError(null);
    const res = await apiPost<GuardianLink>(`/guardians/links/${linkId}/reject`);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadData();
  };

  const handlePermissionToggle = async (
    link: GuardianLink,
    key: GuardianPermission,
    value: boolean,
  ): Promise<void> => {
    setError(null);
    const nextSet = new Set(link.permissions);
    if (value) {
      nextSet.add(key);
    } else {
      nextSet.delete(key);
    }
    const res = await apiPatch<GuardianLink>(`/guardians/links/${link.id}/permissions`, {
      permissions: Array.from(nextSet),
    });
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadData();
  };

  const handleDisconnect = async (linkId: string): Promise<void> => {
    setError(null);
    const res = await apiDelete<GuardianLink>(`/guardians/links/${linkId}`);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadData();
  };

  const copyCode = async (code: string): Promise<void> => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };

  const pendingLinks = links.filter((l) => l.status === 'pending');
  const activeLinks = links.filter((l) => l.status === 'active');

  return (
    <ElderLayout
      title={t('elder.title')}
      backTo="/protect"
      backLabel={t('elder.backLabel')}
    >
      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle as="h2">{t('elder.invite.title')}</CardTitle>
          <CardDescription>{t('elder.invite.description')}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <Button
            type="button"
            size="lg"
            loading={busy}
            onClick={() => {
              void handleGenerateInvite();
            }}
            leftIcon={<KeyRound className="w-5 h-5" />}
          >
            {t('elder.invite.generateButton')}
          </Button>

          {latestInvite && (
            <div className="rounded-lg border border-primary-border bg-primary-soft p-4 space-y-2">
              <p className="text-sm font-medium text-primary-strong">
                {t('elder.invite.activeCodeLabel')}
              </p>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span
                  data-testid="pairing-invite-code"
                  className="font-mono text-2xl font-bold tracking-widest text-text-primary"
                >
                  {latestInvite.code}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    void copyCode(latestInvite.code);
                  }}
                  leftIcon={<Copy className="w-4 h-4" />}
                >
                  {copied ? t('elder.invite.copied') : t('elder.invite.copy')}
                </Button>
              </div>
              <p className="text-xs text-text-secondary">
                {t('elder.invite.expiresAt', {
                  time: new Date(latestInvite.expires_at).toLocaleTimeString(),
                })}
              </p>
            </div>
          )}

          {invites.filter((inv) => inv.status === 'active').length > 0 && (
            <ul className="space-y-2 pt-2">
              {invites
                .filter((inv) => inv.status === 'active')
                .map((inv) => (
                  <li
                    key={inv.invite_id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-3 py-2 text-sm"
                  >
                    <span>
                      {t('elder.invite.pendingInviteItem', {
                        time: new Date(inv.expires_at).toLocaleTimeString(),
                      })}
                    </span>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        void handleRevokeInvite(inv.invite_id);
                      }}
                      leftIcon={<Trash2 className="w-4 h-4" />}
                    >
                      {t('elder.invite.revoke')}
                    </Button>
                  </li>
                ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {pendingLinks.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle as="h2">{t('elder.pending.title')}</CardTitle>
            <CardDescription>{t('elder.pending.description')}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {pendingLinks.map((link) => (
              <div
                key={link.id}
                className="rounded-lg border border-warning/40 bg-warning-soft p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold text-text-primary">
                      {link.guardian_display_name} (@{link.guardian_username})
                    </p>
                    <p className="text-xs text-text-secondary">{t('elder.pending.awaiting')}</p>
                  </div>
                  <Badge variant="warning">{t('status.pending')}</Badge>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => {
                      void handleApprove(link);
                    }}
                  >
                    {t('elder.pending.approve')}
                  </Button>
                  <Button
                    type="button"
                    variant="destructive"
                    size="sm"
                    onClick={() => {
                      void handleReject(link.id);
                    }}
                  >
                    {t('elder.pending.reject')}
                  </Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle as="h2">{t('elder.connected.title')}</CardTitle>
          <CardDescription>{t('elder.connected.description')}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {activeLinks.length === 0 ? (
            <p className="text-sm text-text-secondary">{t('elder.connected.empty')}</p>
          ) : (
            activeLinks.map((link) => (
              <div key={link.id} className="rounded-lg border border-border p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold text-text-primary">
                      {link.guardian_display_name} (@{link.guardian_username})
                    </p>
                  </div>
                  <Badge variant="success">{t('status.active')}</Badge>
                </div>

                <div className="divide-y divide-border">
                  {PERMISSION_KEYS.map((key) => (
                    <Switch
                      key={key}
                      id={`perm-${link.id}-${key}`}
                      checked={link.permissions.includes(key)}
                      onCheckedChange={(checked) => {
                        void handlePermissionToggle(link, key, checked);
                      }}
                      label={t(`permissions.${key}.label`)}
                      description={t(`permissions.${key}.description`)}
                    />
                  ))}
                </div>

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
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </ElderLayout>
  );
}
