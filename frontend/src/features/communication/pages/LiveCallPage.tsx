import { useEffect, useRef, useState, type ReactElement } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { FileText, Mic, MicOff, PhoneOff, Shield, ShieldOff, Volume2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import { useAuth } from '@/features/auth/context/AuthContext';
import { FamilySupportPanel } from '@/features/guardian/components/FamilySupportPanel';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';
import { InterventionPanel } from '@/features/interrupt/components/InterventionPanel';
import { useIntervention } from '@/features/interrupt/hooks/useIntervention';
import { LiveRiskPanel } from '@/features/sense/components/LiveRiskPanel';
import { createIncidentForSession } from '@/features/rescue/api/rescueApi';
import { TakeoverPanel } from '@/features/takeover/components/TakeoverPanel';
import { useTakeover } from '@/features/takeover/hooks/useTakeover';
import { SpeechLanguageSelect } from '@/features/voice/components/SpeechLanguageSelect';
import { TranscriptPanel } from '@/features/voice/components/TranscriptPanel';
import { useVoiceMonitor } from '@/features/voice/hooks/useVoiceMonitor';
import { getCall } from '../api/callsApi';
import { useCall } from '../context/CallContext';
import type { CallRecord } from '../types/call';

function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * Elder-focused live WebRTC call interface with protection activation controls.
 */
export function LiveCallPage(): ReactElement {
  const { callId } = useParams<{ callId: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation('communication');
  const { user } = useAuth();
  const { features } = useProductFeatures();
  const {
    activeCall,
    mediaConnectionState,
    remoteStream,
    getAudioSender,
    muted,
    durationSeconds,
    error,
    autoplayBlocked,
    endCall,
    toggleMute,
    toggleProtection,
    attachRemoteAudioElement,
    retryAudioPlayback,
  } = useCall();

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const prevVolumeRef = useRef<number>(1.0);
  const interventionHandlerRef = useRef<((type: string, payload: Record<string, unknown>) => void) | null>(null);
  const takeoverHandlerRef = useRef<((type: string, payload: Record<string, unknown>) => void) | null>(null);

  const {
    state: voiceState,
    segments,
    riskAssessment,
    senseStatus,
    latestGuardianEvent,
    backpressureCount,
    error: voiceError,
    language: speechLanguage,
    setLanguage: setSpeechLanguage,
    startMonitoring,
    stopMonitoring,
    clearSegments,
    sendClientEvent,
  } = useVoiceMonitor(
    'auto',
    (evType, payload) => {
      interventionHandlerRef.current?.(evType, payload);
    },
    (evType, payload) => {
      if (features.aiCallerTakeover) {
        takeoverHandlerRef.current?.(evType, payload);
      }
    },
  );

  const takeover = useTakeover({
    callId: activeCall?.id ?? callId ?? null,
    getAudioSender,
    sendClientEvent,
    endCall,
    defaultLocale: user?.preferred_locale ?? 'en-IN',
  });
  takeoverHandlerRef.current = takeover.handleServerTakeoverEvent;

  const intervention = useIntervention({
    sendClientEvent,
    onPlaybackActiveChange: (active) => {
      if (audioRef.current) {
        if (active) {
          prevVolumeRef.current = audioRef.current.volume;
          audioRef.current.volume = Math.min(prevVolumeRef.current, 0.2);
        } else {
          audioRef.current.volume = prevVolumeRef.current;
        }
      }
    },
    initialLocale: user?.preferred_locale ?? 'en-IN',
  });
  interventionHandlerRef.current = intervention.handleServerInterventionEvent;

  const [fetchedCall, setFetchedCall] = useState<CallRecord | null>(null);

  useEffect(() => {
    attachRemoteAudioElement(audioRef.current);
    return () => {
      attachRemoteAudioElement(null);
    };
  }, [attachRemoteAudioElement]);

  useEffect(() => {
    if (!callId || activeCall?.id === callId) return;
    void getCall(callId).then((res) => {
      if (res.ok) {
        setFetchedCall(res.data);
      }
    });
  }, [callId, activeCall?.id]);

  const call = activeCall?.id === callId ? activeCall : fetchedCall;
  const isRecipient = Boolean(user && call && user.id === call.recipient_user_id);
  const isActive = Boolean(
    call && ['ringing', 'connecting', 'connected', 'reconnecting'].includes(call.status),
  );
  const backTo = user?.role === 'guardian' ? '/guardian' : '/protect';

  useEffect(() => {
    const shouldMonitor = Boolean(
      isRecipient &&
        isActive &&
        call?.protection_requested &&
        call.protection_session_id &&
        remoteStream &&
        mediaConnectionState === 'connected',
    );
    if (shouldMonitor && call?.protection_session_id && remoteStream) {
      void startMonitoring({
        protectionSessionId: call.protection_session_id,
        source: 'webrtc_remote',
        callId: call.id,
        stream: remoteStream,
      });
    } else {
      stopMonitoring();
      if (!call?.protection_requested) {
        clearSegments();
      }
    }
  }, [
    isRecipient,
    isActive,
    call?.id,
    call?.protection_requested,
    call?.protection_session_id,
    remoteStream,
    mediaConnectionState,
    startMonitoring,
    stopMonitoring,
    clearSegments,
  ]);

  return (
    <ElderLayout title={t('live.title')} backTo={backTo} backLabel={t('live.backLabel')}>
      <audio ref={audioRef} autoPlay playsInline className="sr-only" />

      {(error || voiceError) && (
        <Alert variant="danger" role="alert">
          {error ?? voiceError}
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

      {call ? (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-display text-xl font-bold text-text-primary">
                  {isRecipient ? call.caller_display_name : call.recipient_display_name}
                </h2>
                <Badge variant={call.status === 'connected' ? 'success' : 'neutral'}>
                  {t(`callStatus.${call.status}`)}
                </Badge>
              </div>
              <CardDescription>
                {t('live.mediaStateLabel')}: {mediaConnectionState} ·{' '}
                <span className="font-mono font-semibold" data-testid="live-call-duration">
                  {formatDuration(durationSeconds)}
                </span>
              </CardDescription>
            </CardHeader>

            <CardContent className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={call.screening_status === 'familiar_contact' ? 'primary' : 'warning'}>
                  {call.screening_status === 'familiar_contact'
                    ? t('screening.familiarContact', {
                        name: call.matched_contact_name ?? '',
                        relationship: call.matched_contact_relationship ?? '',
                      })
                    : call.screening_status === 'unrecognized_caller'
                      ? t('screening.unrecognizedCaller')
                      : t('screening.unavailable')}
                </Badge>
                <Badge variant={muted ? 'warning' : 'neutral'}>
                  {muted ? t('live.micMuted') : t('live.micActive')}
                </Badge>
              </div>

              <Alert
                variant={call.protection_requested ? 'info' : 'warning'}
                title={
                  call.protection_requested
                    ? t('live.protectionRequestedTitle')
                    : t('live.protectionOffTitle')
                }
              >
                {call.protection_requested
                  ? t('live.protectionRequestedBody')
                  : t('live.protectionOffBody')}
              </Alert>

              {isActive && (
                <div className="space-y-3 pt-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="elder"
                    fullWidth
                    onClick={toggleMute}
                    leftIcon={muted ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
                  >
                    {muted ? t('controls.unmute') : t('controls.mute')}
                  </Button>

                  {isRecipient && (
                    <Button
                      type="button"
                      variant={call.protection_requested ? 'secondary' : 'primary'}
                      size="elder"
                      fullWidth
                      onClick={() => {
                        toggleProtection(!call.protection_requested);
                      }}
                      leftIcon={
                        call.protection_requested ? (
                          <ShieldOff className="w-5 h-5" />
                        ) : (
                          <Shield className="w-5 h-5" />
                        )
                      }
                    >
                      {call.protection_requested
                        ? t('controls.disableProtection')
                        : t('controls.enableProtection')}
                    </Button>
                  )}

                  <Button
                    type="button"
                    variant="destructive"
                    size="elder"
                    fullWidth
                    onClick={endCall}
                    leftIcon={<PhoneOff className="w-5 h-5" />}
                  >
                    {t('controls.endCall')}
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {isRecipient && call.protection_requested && (
            <div className="space-y-4">
              <SpeechLanguageSelect
                id="live-call-speech-language"
                value={speechLanguage}
                onChange={setSpeechLanguage}
              />
              <InterventionPanel
                intervention={intervention.activeIntervention}
                playbackStatus={intervention.playbackStatus}
                acknowledged={intervention.acknowledged}
                supportRecommended={intervention.supportRecommended}
                spokenEnabled={intervention.spokenEnabled}
                volume={intervention.volume}
                warningLocale={intervention.warningLocale}
                onEnableAudio={() => {
                  void intervention.enableSpokenAudio();
                }}
                onAcknowledge={intervention.acknowledgeWarning}
                onRepeat={intervention.repeatWarning}
                onStopWarning={() => {
                  intervention.stopPlayback(true);
                }}
                onToggleSpoken={intervention.toggleSpoken}
                onVolumeChange={intervention.setVolume}
                onLocaleChange={intervention.setWarningLocale}
              />
              <LiveRiskPanel assessment={riskAssessment} senseStatus={senseStatus} />
              {features.aiCallerTakeover && (
                <TakeoverPanel
                  eligible={isActive && mediaConnectionState === 'connected'}
                  highRiskActive={riskAssessment?.risk_level === 'high'}
                  state={takeover.state}
                  dialogOpen={takeover.dialogOpen}
                  activeSpokenText={takeover.activeSpokenText}
                  micIsolated={takeover.micIsolated}
                  trackReplaced={takeover.trackReplaced}
                  remainingSeconds={takeover.remainingSeconds}
                  error={takeover.error}
                  onOpenDialog={() => {
                    takeover.setDialogOpen(true);
                  }}
                  onCloseDialog={() => {
                    takeover.setDialogOpen(false);
                  }}
                  onAuthorize={(chosenScope) => {
                    void takeover.startAuthorizedTakeover(chosenScope);
                  }}
                  onCancelTakeover={() => {
                    void takeover.cancelAndRestore();
                  }}
                  onEndCall={endCall}
                />
              )}
              {features.automaticFamilyAlerts && (
                <FamilySupportPanel
                  protectionSessionId={call.protection_session_id}
                  incomingGuardianEvent={latestGuardianEvent}
                />
              )}
              {call.protection_session_id && (
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  fullWidth
                  leftIcon={<FileText className="w-5 h-5" />}
                  onClick={() => {
                    if (!call.protection_session_id) return;
                    void createIncidentForSession(call.protection_session_id, 'webrtc').then((res) => {
                      if (res.ok) {
                        navigate(`/protect/incidents/${res.data.id}`);
                      }
                    });
                  }}
                >
                  {t('rescue:prepareButton')}
                </Button>
              )}
              <TranscriptPanel
                state={voiceState}
                segments={segments}
                backpressureCount={backpressureCount}
              />
            </div>
          )}
        </>
      ) : (
        <Card>
          <CardContent className="py-8">
            <p className="text-text-secondary">{t('live.notFound')}</p>
          </CardContent>
        </Card>
      )}
    </ElderLayout>
  );
}
