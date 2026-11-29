import { useEffect, useRef, useState, type ReactElement } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  Mic,
  MicOff,
  PhoneOff,
  Shield,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
  Volume2,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/features/auth/context/AuthContext';
import { useIntervention } from '@/features/interrupt/hooks/useIntervention';
import { unlockWarningAudio } from '@/features/interrupt/services/warningAudioService';
import type { SenseRiskLevel } from '@/features/sense/types/sense';
import {
  resolveScreenRiskPresentation,
  toPlainLanguageIndicator,
  useStabilizedRiskLevel,
} from '@/features/sense/utils/riskVisualState';
import { SpeechLanguageSelect } from '@/features/voice/components/SpeechLanguageSelect';
import { useVoiceMonitor } from '@/features/voice/hooks/useVoiceMonitor';
import { cn } from '@/lib/cn';
import { getCall } from '../api/callsApi';
import { CallEndedSummary } from '../components/CallEndedSummary';
import { CallRiskBanner } from '../components/CallRiskBanner';
import { useCall } from '../context/CallContext';
import type { CallRecord } from '../types/call';

function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  const first = parts[0];
  const last = parts[parts.length - 1];
  if (!first) return '?';
  if (parts.length === 1 || !last) return first.slice(0, 2).toUpperCase();
  return `${first.charAt(0)}${last.charAt(0)}`.toUpperCase();
}

/**
 * Dedicated full-height phone-call interface with dynamic risk-reactive visual states
 * and automatic spoken warnings in Phase 2.
 */
export function LiveCallPage(): ReactElement {
  const { callId } = useParams<{ callId: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation('communication');
  const { user } = useAuth();

  const {
    activeCall,
    mediaConnectionState,
    remoteStream,
    muted,
    autoplayBlocked,
    error: callError,
    endCall,
    toggleMute,
    toggleProtection,
    attachRemoteAudioElement,
    retryAudioPlayback,
  } = useCall();

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const prevVolumeRef = useRef<number>(1.0);
  const monitoringKeyRef = useRef<string | null>(null);
  const interventionHandlerRef = useRef<((type: string, payload: Record<string, unknown>) => void) | null>(null);

  const [peakRisk, setPeakRisk] = useState<SenseRiskLevel>('low');
  const [detectedIndicators, setDetectedIndicators] = useState<string[]>([]);
  const [elapsedSeconds, setElapsedSeconds] = useState<number>(0);
  const [finalDuration, setFinalDuration] = useState<number>(0);

  const {
    state: voiceState,
    riskAssessment,
    error: voiceError,
    language: speechLanguage,
    setLanguage: setSpeechLanguage,
    startMonitoring,
    stopMonitoring,
    clearSegments,
    sendClientEvent,
  } = useVoiceMonitor('auto', (evType, payload) => {
    interventionHandlerRef.current?.(evType, payload);
  });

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
    if (call?.status !== 'connected') {
      return;
    }
    const id = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => {
      window.clearInterval(id);
    };
  }, [call?.status]);

  useEffect(() => {
    if (isActive && elapsedSeconds > 0) {
      setFinalDuration(elapsedSeconds);
    }
  }, [isActive, elapsedSeconds]);

  useEffect(() => {
    if (!riskAssessment) return;
    const rank = (lvl: SenseRiskLevel): number =>
      lvl === 'high' ? 3 : lvl === 'elevated' ? 2 : lvl === 'low' ? 1 : 0;
    setPeakRisk((prev) => (rank(riskAssessment.risk_level) > rank(prev) ? riskAssessment.risk_level : prev));
    if (riskAssessment.signals.length > 0) {
      setDetectedIndicators((prev) => {
        const merged = new Set(prev);
        for (const sig of riskAssessment.signals) {
          merged.add(toPlainLanguageIndicator(sig));
        }
        return Array.from(merged);
      });
    }
  }, [riskAssessment]);

  useEffect(() => {
    const shouldMonitor = Boolean(
      isRecipient &&
        isActive &&
        call?.protection_requested &&
        call.protection_session_id &&
        remoteStream &&
        mediaConnectionState === 'connected',
    );
    const nextKey = shouldMonitor && call?.protection_session_id && remoteStream
      ? `${call.id}:${call.protection_session_id}:${remoteStream.id}`
      : null;

    if (nextKey) {
      if (monitoringKeyRef.current !== nextKey && call?.protection_session_id && remoteStream) {
        monitoringKeyRef.current = nextKey;
        void startMonitoring({
          protectionSessionId: call.protection_session_id,
          source: 'webrtc_remote',
          callId: call.id,
          stream: remoteStream,
        });
      }
    } else if (monitoringKeyRef.current !== null) {
      monitoringKeyRef.current = null;
      stopMonitoring();
      intervention.stopPlayback(false);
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
    intervention,
  ]);

  useEffect(() => {
    return () => {
      monitoringKeyRef.current = null;
      stopMonitoring();
      intervention.stopPlayback(false);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const stabilizedRisk = useStabilizedRiskLevel(
    riskAssessment,
    Boolean(isActive && isRecipient && call?.protection_requested),
  );

  const riskPresentation = resolveScreenRiskPresentation({
    monitoringRequested: Boolean(isRecipient && call?.protection_requested),
    voiceState,
    voiceError,
    stabilizedRisk,
    assessment: riskAssessment,
    activeIntervention: intervention.activeIntervention,
  });

  // Recipients see the caller as "Unknown Caller" to preserve anonymity —
  // RUKO's detection works on what is said, not who is calling.
  const peerName = call
    ? isRecipient
      ? 'Unknown Caller'
      : call.recipient_display_name
    : '';
  const peerUsername = call
    ? isRecipient
      ? 'unknown'
      : call.recipient_username
    : '';

  const connectionLabel =
    mediaConnectionState === 'connected'
      ? t('liveCall.connected')
      : mediaConnectionState === 'reconnecting'
        ? 'Reconnecting…'
        : call
          ? t(`status.${call.status}`)
          : 'Connecting…';

  if (!call) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center p-6">
        <div className="text-center space-y-4">
          <p className="text-base text-text-secondary">{t('liveCall.loading')}</p>
          <Button
            type="button"
            variant="outline"
            onClick={() => {
              navigate(backTo);
            }}
          >
            {t('liveCall.returnHome')}
          </Button>
        </div>
      </div>
    );
  }

  // Post-call clean summary
  if (!isActive) {
    const summaryDuration = finalDuration > 0 ? finalDuration : elapsedSeconds;
    return (
      <>
        <audio ref={audioRef} autoPlay playsInline className="hidden" />
        <CallEndedSummary
          peerName={peerName}
          peerUsername={peerUsername}
          durationFormatted={formatDuration(summaryDuration)}
          peakRisk={peakRisk}
          detectedIndicators={detectedIndicators}
          isRecipient={isRecipient}
          protectionSessionId={call.protection_session_id}
          backTo={backTo}
        />
      </>
    );
  }

  // Active full-height phone-call experience
  return (
    <div
      className={cn(
        'min-h-screen flex flex-col justify-between transition-colors duration-300',
        isRecipient ? riskPresentation.containerClass : 'bg-background text-text-primary',
      )}
    >
      <audio ref={audioRef} autoPlay playsInline className="hidden" />

      {/* Top status bar */}
      <header className="px-4 sm:px-6 pt-5 pb-3 flex flex-wrap items-center justify-between gap-3 max-w-3xl w-full mx-auto">
        {isRecipient ? (
          <span
            role="status"
            className={cn(
              'inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm font-semibold',
              riskPresentation.badgeClass,
            )}
          >
            {riskPresentation.tone === 'high' ? (
              <ShieldAlert className="w-4 h-4" aria-hidden="true" />
            ) : riskPresentation.tone === 'elevated' ? (
              <AlertTriangle className="w-4 h-4" aria-hidden="true" />
            ) : riskPresentation.tone === 'unavailable' ? (
              <ShieldOff className="w-4 h-4" aria-hidden="true" />
            ) : (
              <ShieldCheck className="w-4 h-4" aria-hidden="true" />
            )}
            <span>{riskPresentation.statusLabel}</span>
          </span>
        ) : (
          <RukoLogo size="sm" />
        )}

        <div className="flex items-center gap-3 text-sm font-medium">
          <span className="text-text-secondary">{connectionLabel}</span>
          <span className="font-mono text-base font-semibold tabular-nums">
            {formatDuration(elapsedSeconds)}
          </span>
        </div>
      </header>

      {/* Center caller identity + contextual warning */}
      <main className="flex-1 flex flex-col items-center justify-center px-4 py-6 text-center max-w-xl w-full mx-auto space-y-6">
        <div className="space-y-3">
          <div
            className={cn(
              'mx-auto w-24 h-24 rounded-full flex items-center justify-center text-2xl font-display font-bold border-2 shadow-sm',
              riskPresentation.tone === 'high' && isRecipient
                ? 'bg-red-100 text-red-900 border-red-300'
                : riskPresentation.tone === 'elevated' && isRecipient
                  ? 'bg-amber-100 text-amber-900 border-amber-300'
                  : 'bg-surface text-primary-strong border-primary/30',
            )}
            aria-hidden="true"
          >
            {getInitials(peerName)}
          </div>
          <div>
            <h1 className="font-display text-3xl font-bold tracking-tight">{peerName}</h1>
            <p className="text-sm opacity-75">@{peerUsername}</p>
          </div>
        </div>

        {(callError || autoplayBlocked) && (
          <div className="w-full space-y-2">
            {callError && (
              <Alert variant="danger" role="alert">
                {callError}
              </Alert>
            )}
            {autoplayBlocked && (
              <Button
                type="button"
                variant="outline"
                size="lg"
                onClick={() => {
                  void unlockWarningAudio();
                  void retryAudioPlayback();
                }}
              >
                {t('liveCall.enableAudio')}
              </Button>
            )}
          </div>
        )}

        {isRecipient && riskPresentation.tone !== 'normal' && (
          <CallRiskBanner
            presentation={riskPresentation}
            isPlayingWarning={intervention.playbackStatus === 'playing'}
          />
        )}

        {isRecipient && riskPresentation.tone === 'normal' && intervention.playbackStatus === 'playing' && (
          <p className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-800">
            <Volume2 className="w-4 h-4" aria-hidden="true" />
            <span>Speaking safety warning…</span>
          </p>
        )}

        {isRecipient && call.protection_requested && (
          <details className="w-full max-w-sm text-left rounded-lg border border-black/10 bg-white/70 px-3.5 py-2 text-xs">
            <summary className="cursor-pointer font-medium text-text-secondary">
              Call language
            </summary>
            <div className="pt-2">
              <SpeechLanguageSelect
                id="live-call-speech-language"
                value={speechLanguage}
                onChange={setSpeechLanguage}
              />
            </div>
          </details>
        )}
      </main>

      {/* Bottom phone controls */}
      <footer className="px-4 sm:px-6 pb-8 pt-4 max-w-xl w-full mx-auto space-y-3">
        <div className="grid grid-cols-2 gap-3">
          <Button
            type="button"
            variant={muted ? 'secondary' : 'outline'}
            size="lg"
            fullWidth
            className="bg-white/90"
            onClick={toggleMute}
            leftIcon={muted ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
          >
            {muted ? t('liveCall.unmute') : t('liveCall.mute')}
          </Button>

          {isRecipient ? (
            <Button
              type="button"
              variant={call.protection_requested ? 'primary' : 'outline'}
              size="lg"
              fullWidth
              onClick={() => {
                void unlockWarningAudio();
                toggleProtection(!call.protection_requested);
              }}
              leftIcon={
                call.protection_requested ? (
                  <Shield className="w-5 h-5" />
                ) : (
                  <ShieldOff className="w-5 h-5" />
                )
              }
            >
              {call.protection_requested
                ? t('liveCall.protectionOn')
                : t('liveCall.protectionOff')}
            </Button>
          ) : (
            <div className="flex items-center justify-center rounded-lg border border-border bg-surface px-3 text-xs text-text-secondary">
              Caller view
            </div>
          )}
        </div>

        <Button
          type="button"
          variant="destructive"
          size="elder"
          fullWidth
          className={cn(
            'shadow-md',
            isRecipient && riskPresentation.tone === 'high' && 'ring-4 ring-red-300',
          )}
          onClick={() => {
            intervention.stopPlayback(false);
            stopMonitoring();
            endCall();
          }}
          leftIcon={<PhoneOff className="w-6 h-6" />}
        >
          {t('liveCall.endCall')}
        </Button>
      </footer>
    </div>
  );
}
