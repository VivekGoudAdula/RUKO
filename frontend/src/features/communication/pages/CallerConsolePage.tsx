import { useEffect, useRef, useState, type FormEvent, type ReactElement } from 'react';
import { Mic, MicOff, PhoneCall, PhoneOff, Volume2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useCall } from '../context/CallContext';

function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * Controlled demonstration caller console for initiating real WebRTC audio calls.
 */
export function CallerConsolePage(): ReactElement {
  const { t } = useTranslation('communication');
  const {
    activeCall,
    wsConnected,
    mediaConnectionState,
    muted,
    durationSeconds,
    error,
    autoplayBlocked,
    startCall,
    endCall,
    toggleMute,
    attachRemoteAudioElement,
    retryAudioPlayback,
  } = useCall();

  const [recipientUsername, setRecipientUsername] = useState('');
  const [callerPhone, setCallerPhone] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    attachRemoteAudioElement(audioRef.current);
    return () => {
      attachRemoteAudioElement(null);
    };
  }, [attachRemoteAudioElement]);

  const isCallInProgress = Boolean(
    activeCall &&
      ['ringing', 'connecting', 'connected', 'reconnecting'].includes(activeCall.status),
  );

  const handleStart = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setSubmitting(true);
    await startCall(recipientUsername, callerPhone);
    setSubmitting(false);
  };

  return (
    <PublicLayout>
      <PageContainer size="narrow" className="py-10 space-y-6">
        <PageHeader title={t('caller.title')} description={t('caller.subtitle')} />

        <audio ref={audioRef} autoPlay playsInline className="sr-only" />

        <Alert variant="info" title={t('caller.controlledNoticeTitle')}>
          {t('caller.controlledNoticeBody')}
        </Alert>

        {!wsConnected && (
          <Alert variant="warning" role="status">
            {t('common.wsDisconnected')}
          </Alert>
        )}

        {error && (
          <Alert variant="danger" role="alert">
            {error}
          </Alert>
        )}

        {autoplayBlocked && (
          <Alert variant="warning" title={t('common.autoplayTitle')}>
            <div className="space-y-2">
              <p>{t('common.autoplayBody')}</p>
              <Button
                type="button"
                size="sm"
                leftIcon={<Volume2 className="w-4 h-4" />}
                onClick={() => {
                  void retryAudioPlayback();
                }}
              >
                {t('common.enableAudio')}
              </Button>
            </div>
          </Alert>
        )}

        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitleAsH2 title={t('caller.formTitle')} />
              <Badge variant={wsConnected ? 'success' : 'neutral'}>
                {wsConnected ? t('common.wsReady') : t('common.wsConnecting')}
              </Badge>
            </div>
            <CardDescription>{t('caller.formDescription')}</CardDescription>
          </CardHeader>

          <CardContent>
            {!isCallInProgress ? (
              <form
                onSubmit={(e) => {
                  void handleStart(e);
                }}
                className="space-y-4"
              >
                <Input
                  id="caller-recipient-username"
                  label={t('caller.fields.recipientUsername')}
                  description={t('caller.fields.recipientHint')}
                  required
                  value={recipientUsername}
                  onChange={(e) => {
                    setRecipientUsername(e.target.value);
                  }}
                />

                <Input
                  id="caller-demo-phone"
                  label={t('caller.fields.phone')}
                  description={t('caller.fields.phoneHint')}
                  value={callerPhone}
                  onChange={(e) => {
                    setCallerPhone(e.target.value);
                  }}
                />

                <Button
                  type="submit"
                  size="lg"
                  fullWidth
                  loading={submitting}
                  disabled={!wsConnected}
                  leftIcon={<PhoneCall className="w-5 h-5" />}
                >
                  {t('caller.startCall')}
                </Button>
              </form>
            ) : (
              activeCall && (
                <div className="space-y-5">
                  <div className="rounded-lg border border-border bg-surface-muted p-4 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-semibold text-lg text-text-primary">
                          {activeCall.recipient_display_name} (@{activeCall.recipient_username})
                        </p>
                        <p className="text-sm text-text-secondary">
                          {t(`callStatus.${activeCall.status}`)} · {mediaConnectionState}
                        </p>
                      </div>
                      <span
                        data-testid="caller-duration"
                        className="font-mono text-xl font-bold text-text-primary"
                      >
                        {formatDuration(durationSeconds)}
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-3">
                    <Button
                      type="button"
                      variant="outline"
                      size="lg"
                      onClick={toggleMute}
                      leftIcon={
                        muted ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />
                      }
                    >
                      {muted ? t('controls.unmute') : t('controls.mute')}
                    </Button>

                    <Button
                      type="button"
                      variant="destructive"
                      size="lg"
                      onClick={endCall}
                      leftIcon={<PhoneOff className="w-5 h-5" />}
                    >
                      {activeCall.status === 'ringing'
                        ? t('controls.cancelCall')
                        : t('controls.endCall')}
                    </Button>
                  </div>
                </div>
              )
            )}
          </CardContent>
        </Card>
      </PageContainer>
    </PublicLayout>
  );
}

function CardTitleAsH2({ title }: { title: string }): ReactElement {
  return (
    <h2 className="font-display text-lg font-semibold leading-snug text-text-primary">
      {title}
    </h2>
  );
}
