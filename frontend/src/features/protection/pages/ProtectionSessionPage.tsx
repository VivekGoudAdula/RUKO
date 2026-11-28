import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { useAuth } from '@/features/auth/context/AuthContext';
import { apiGet, apiPost } from '@/services/apiClient';
import type { ProtectionSession } from '@/types/api';

/**
 * Protection session detail and deterministic lifecycle control page.
 */
export function ProtectionSessionPage(): ReactElement {
  const { sessionId } = useParams<{ sessionId: string }>();
  const { t } = useTranslation('sessions');
  const { user } = useAuth();

  const [session, setSession] = useState<ProtectionSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSession = useCallback(async () => {
    if (!sessionId) return;
    setLoading(true);
    const result = await apiGet<ProtectionSession>(`/sessions/${sessionId}`);
    if (result.ok) {
      setSession(result.data);
      setError(null);
    } else {
      setError(result.error);
    }
    setLoading(false);
  }, [sessionId]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const runAction = async (action: 'ready' | 'end' | 'cancel' | 'join' | 'leave'): Promise<void> => {
    if (!sessionId) return;
    setError(null);
    setBusyAction(action);
    const result = await apiPost<ProtectionSession>(`/sessions/${sessionId}/${action}`);
    setBusyAction(null);

    if (!result.ok) {
      setError(result.error);
      return;
    }
    setSession(result.data);
  };

  const backTarget = user?.role === 'guardian' ? '/guardian' : '/protect';
  const isOwner = Boolean(user && session && user.id === session.owner_id);
  const activeParticipant = Boolean(
    user && session?.participants.some((p) => p.user_id === user.id && p.left_at === null),
  );

  return (
    <ElderLayout
      title={t('detail.title')}
      backTo={backTarget}
      backLabel={t('detail.backLabel')}
    >
      <Alert variant="info" title={t('detail.futureAudioTitle')}>
        {t('detail.futureAudioBody')}
      </Alert>

      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      {loading ? (
        <div className="flex items-center gap-3 py-8 text-text-secondary">
          <Spinner />
          <span>{t('detail.loading')}</span>
        </div>
      ) : (
        session && (
          <>
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle as="h2">{t('detail.summaryTitle')}</CardTitle>
                  <Badge variant={session.status === 'ready' ? 'success' : 'neutral'}>
                    {t(`status.${session.status}`)}
                  </Badge>
                </div>
                <CardDescription>
                  {t('detail.ownerLabel')}: {session.owner_display_name} · {session.preferred_locale}
                </CardDescription>
              </CardHeader>

              <CardContent className="space-y-4">
                <p className="text-sm text-text-secondary">
                  {session.monitoring_requested
                    ? t('detail.monitoringRequestedYes')
                    : t('detail.monitoringRequestedNo')}
                </p>

                <div className="flex flex-wrap gap-3">
                  {isOwner && session.status === 'created' && (
                    <Button
                      type="button"
                      size="lg"
                      loading={busyAction === 'ready'}
                      onClick={() => {
                        void runAction('ready');
                      }}
                    >
                      {t('detail.actions.markReady')}
                    </Button>
                  )}

                  {isOwner && (session.status === 'created' || session.status === 'ready') && (
                    <>
                      <Button
                        type="button"
                        variant="secondary"
                        size="lg"
                        loading={busyAction === 'end'}
                        onClick={() => {
                          void runAction('end');
                        }}
                      >
                        {t('detail.actions.end')}
                      </Button>
                      <Button
                        type="button"
                        variant="destructive"
                        size="lg"
                        loading={busyAction === 'cancel'}
                        onClick={() => {
                          void runAction('cancel');
                        }}
                      >
                        {t('detail.actions.cancel')}
                      </Button>
                    </>
                  )}

                  {!isOwner &&
                    user?.role === 'guardian' &&
                    (session.status === 'created' || session.status === 'ready') && (
                      <>
                        {!activeParticipant ? (
                          <Button
                            type="button"
                            size="lg"
                            loading={busyAction === 'join'}
                            onClick={() => {
                              void runAction('join');
                            }}
                          >
                            {t('detail.actions.join')}
                          </Button>
                        ) : (
                          <Button
                            type="button"
                            variant="outline"
                            size="lg"
                            loading={busyAction === 'leave'}
                            onClick={() => {
                              void runAction('leave');
                            }}
                          >
                            {t('detail.actions.leave')}
                          </Button>
                        )}
                      </>
                    )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle as="h2">{t('detail.participantsTitle')}</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2.5">
                  {session.participants.map((participant) => (
                    <li
                      key={participant.user_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-3 py-2 text-sm"
                    >
                      <div>
                        <span className="font-medium text-text-primary">
                          {participant.display_name}
                        </span>{' '}
                        <span className="text-text-muted">({participant.participant_role})</span>
                      </div>
                      <Badge variant={participant.left_at ? 'neutral' : 'primary'}>
                        {participant.left_at
                          ? t('detail.participantLeft')
                          : t('detail.participantActive')}
                      </Badge>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </>
        )
      )}
    </ElderLayout>
  );
}
