import { useEffect, useRef, useState, type ReactElement } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  FileText,
  Mic,
  PhoneOff,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
  Volume2,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { useAuth } from '@/features/auth/context/AuthContext';
import { useIntervention } from '@/features/interrupt/hooks/useIntervention';
import { unlockWarningAudio } from '@/features/interrupt/services/warningAudioService';
import { createIncidentForSession } from '@/features/rescue/api/rescueApi';
import {
  resolveScreenRiskPresentation,
  useStabilizedRiskLevel,
} from '@/features/sense/utils/riskVisualState';
import { cn } from '@/lib/cn';
import { apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type { ConsentState, ProtectionSession } from '@/types/api';
import { SpeechLanguageSelect } from '../components/SpeechLanguageSelect';
import { useVoiceMonitor } from '../hooks/useVoiceMonitor';
import type { ModelReadiness, SpeechLanguage } from '../types/voice';

function defaultSpeechLang(locale?: string): SpeechLanguage {
  if (locale?.startsWith('hi')) return 'hi';
  if (locale?.startsWith('te')) return 'te';
  if (locale?.startsWith('ta')) return 'ta';
  if (locale?.startsWith('bn')) return 'bn';
  return 'auto';
}

function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * Simplified, risk-reactive standalone Mode B speakerphone protection screen (/protect/listen).
 * Uses a second-device ambient microphone to monitor audible speakerphone calls.
 */
export function SpeakerphoneListenPage(): ReactElement {
  const { t } = useTranslation(['voice', 'rescue']);
  const navigate = useNavigate();
  const { user } = useAuth();
  const interventionRef = useRef<((type: string, payload: Record<string, unknown>) => void) | null>(null);
  const {
    state,
    modelReadiness,
    riskAssessment,
    error,
    language,
    setLanguage,
    refreshModelReadiness,
    startMonitoring,
    stopMonitoring,
    sendClientEvent,
    setEchoPlaybackGate,
  } = useVoiceMonitor(defaultSpeechLang(user?.preferred_locale), (evType, payload) => {
    interventionRef.current?.(evType, payload);
  });

  const intervention = useIntervention({
    sendClientEvent,
    onPlaybackActiveChange: setEchoPlaybackGate,
    initialLocale: user?.preferred_locale ?? 'en-IN',
  });
  interventionRef.current = intervention.handleServerInterventionEvent;

  const [hasConsent, setHasConsent] = useState<boolean | null>(null);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const sessionIdRef = useRef<string | null>(null);
  const [lastSessionId, setLastSessionId] = useState<string | null>(null);

  useEffect(() => {
    void refreshModelReadiness();
    void apiGet<{ consents: ConsentState[] }>('/consents').then((res) => {
      if (res.ok) {
        const item = res.data.consents.find((c) => c.scope === 'protection_monitoring');
        setHasConsent(Boolean(item?.granted));
      }
    });
  }, [refreshModelReadiness]);

  const isListening =
    state === 'listening' ||
    state === 'speech_detected' ||
    state === 'transcribing' ||
    state === 'connecting' ||
    state === 'initializing' ||
    state === 'degraded';

  useEffect(() => {
    if (!isListening) return;
    setElapsedSeconds(0);
    const id = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => {
      window.clearInterval(id);
    };
  }, [isListening]);

  const stabilizedRisk = useStabilizedRiskLevel(riskAssessment, isListening);
  const riskPresentation = resolveScreenRiskPresentation({
    monitoringRequested: isListening || state === 'error' || state === 'unavailable',
    hasConsent,
    voiceState: state,
    voiceError: error ?? sessionError,
    stabilizedRisk,
    assessment: riskAssessment,
    activeIntervention: intervention.activeIntervention,
  });

  const handleGrantConsent = async (): Promise<void> => {
    setSessionError(null);
    const res = await apiPatch('/consents/protection_monitoring', {
      granted: true,
      policy_version: 'prototype-v1',
    });
    if (res.ok) {
      setHasConsent(true);
    } else {
      setSessionError(res.error);
    }
  };

  const handleToggleMonitoring = async (): Promise<void> => {
    setSessionError(null);
    if (isListening) {
      intervention.resetInterventionState();
      stopMonitoring();
      if (sessionIdRef.current) {
        void apiPost(`/sessions/${sessionIdRef.current}/end`);
        sessionIdRef.current = null;
      }
      return;
    }

    void unlockWarningAudio();

    const createRes = await apiPost<ProtectionSession>('/sessions', {
      preferred_locale: user?.preferred_locale ?? 'en-IN',
      monitoring_requested: true,
    });
    if (!createRes.ok) {
      setSessionError(createRes.error);
      return;
    }

    const readyRes = await apiPost<ProtectionSession>(`/sessions/${createRes.data.id}/ready`);
    if (!readyRes.ok) {
      setSessionError(readyRes.error);
      return;
    }

    sessionIdRef.current = readyRes.data.id;
    setLastSessionId(readyRes.data.id);
    await startMonitoring({
      protectionSessionId: readyRes.data.id,
      source: 'ambient_microphone',
    });
  };

  const handleRetryModel = async (): Promise<void> => {
    await apiPost<ModelReadiness>('/voice/retry');
    await refreshModelReadiness();
  };

  const showReactiveSurface =
    isListening || state === 'error' || state === 'unavailable' || hasConsent === false;

  return (
    <ElderLayout title={t('listen.title')} backTo="/protect" backLabel={t('listen.backLabel')}>
      {hasConsent === false && (
        <Alert variant="warning" title={t('listen.consentRequiredTitle')}>
          <div className="space-y-3">
            <p>{t('listen.consentRequiredBody')}</p>
            <Button
              type="button"
              size="lg"
              onClick={() => {
                void handleGrantConsent();
              }}
            >
              {t('listen.grantConsentButton')}
            </Button>
          </div>
        </Alert>
      )}

      {(error || sessionError) && (
        <Alert variant="danger" role="alert">
          {error ?? sessionError}
        </Alert>
      )}

      <Card
        className={cn(
          'transition-colors duration-300 border-2',
          showReactiveSurface
            ? riskPresentation.containerClass
            : 'bg-surface border-border text-text-primary',
          riskPresentation.tone === 'high' && isListening && 'border-red-400',
          riskPresentation.tone === 'elevated' && isListening && 'border-amber-300',
        )}
      >
        <CardContent className="p-6 sm:p-8 space-y-6">
          {/* Status + Duration bar */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              {showReactiveSurface ? (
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
                <Badge variant={modelReadiness?.status === 'ready' ? 'success' : 'neutral'}>
                  {modelReadiness
                    ? t(`modelStatus.${modelReadiness.status}`, { model: modelReadiness.model })
                    : 'Ready to listen'}
                </Badge>
              )}
            </div>

            {isListening && (
              <span className="font-mono text-lg font-semibold tabular-nums">
                {formatDuration(elapsedSeconds)}
              </span>
            )}
          </div>

          {/* Contextual warning when elevated / high / unavailable */}
          {showReactiveSurface && riskPresentation.tone !== 'normal' && (
            <div
              role={riskPresentation.tone === 'high' ? 'alert' : 'status'}
              className={cn(
                'rounded-2xl border-2 p-5 space-y-2 bg-white',
                riskPresentation.tone === 'high'
                  ? 'border-red-500 text-red-950'
                  : riskPresentation.tone === 'elevated'
                    ? 'border-amber-400 text-amber-950'
                    : 'border-slate-300 text-slate-900',
              )}
            >
              <div className="flex items-center gap-2.5 font-display text-xl font-bold">
                {riskPresentation.tone === 'high' ? (
                  <ShieldAlert className="w-6 h-6 text-red-600 shrink-0" aria-hidden="true" />
                ) : riskPresentation.tone === 'elevated' ? (
                  <AlertTriangle className="w-6 h-6 text-amber-600 shrink-0" aria-hidden="true" />
                ) : (
                  <ShieldOff className="w-6 h-6 text-slate-600 shrink-0" aria-hidden="true" />
                )}
                <span>{riskPresentation.headline}</span>
              </div>
              <p className="text-base font-medium leading-relaxed">{riskPresentation.instruction}</p>
              {intervention.playbackStatus === 'playing' && (
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary-strong pt-1">
                  <Volume2 className="w-4 h-4" aria-hidden="true" />
                  <span>Speaking safety warning…</span>
                </p>
              )}
            </div>
          )}

          {isListening && riskPresentation.tone === 'normal' && (
            <div className="rounded-xl border border-teal-200 bg-white/80 p-4 space-y-1">
              <p className="font-semibold text-teal-950">Protection active</p>
              <p className="text-sm text-teal-900">
                Place this device near your phone on speakerphone. RUKO is listening silently for
                signs of pressure or coercion.
              </p>
              {intervention.playbackStatus === 'playing' && (
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-800 pt-1">
                  <Volume2 className="w-4 h-4" aria-hidden="true" />
                  <span>Speaking safety warning…</span>
                </p>
              )}
            </div>
          )}

          {!isListening && (
            <SpeechLanguageSelect
              id="listen-speech-language"
              value={language}
              onChange={setLanguage}
            />
          )}

          {/* Primary Action Button */}
          <div className="space-y-3">
            <Button
              type="button"
              size="elder"
              fullWidth
              variant={isListening ? 'destructive' : 'primary'}
              disabled={hasConsent === false}
              leftIcon={isListening ? <PhoneOff className="w-6 h-6" /> : <Mic className="w-6 h-6" />}
              onClick={() => {
                void handleToggleMonitoring();
              }}
            >
              {isListening ? 'Stop monitoring' : t('listen.startButton')}
            </Button>

            {modelReadiness?.status === 'unavailable' && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                leftIcon={<RefreshCw className="w-4 h-4" />}
                onClick={() => {
                  void handleRetryModel();
                }}
              >
                {t('listen.retryModel')}
              </Button>
            )}
          </div>

          <p className="text-sm text-center text-text-secondary">
            To end the actual cellular call, hang up manually on your phone.
          </p>

          {!isListening && lastSessionId && (
            <Button
              type="button"
              variant="outline"
              size="lg"
              fullWidth
              leftIcon={<FileText className="w-5 h-5" />}
              onClick={() => {
                void createIncidentForSession(lastSessionId, 'speakerphone').then((res) => {
                  if (res.ok) {
                    navigate(`/protect/incidents/${res.data.id}`);
                  } else {
                    setSessionError(res.error);
                  }
                });
              }}
            >
              {t('rescue:prepareButton')}
            </Button>
          )}

          <details className="rounded-lg border border-border bg-white/70 px-3.5 py-2.5 text-xs text-text-secondary">
            <summary className="cursor-pointer font-medium text-text-primary">
              {t('listen.secondDeviceTitle')}
            </summary>
            <div className="mt-2 space-y-2 leading-relaxed">
              <p>{t('listen.secondDeviceBody')}</p>
              <ol className="list-decimal list-inside space-y-1">
                <li>{t('listen.steps.step1')}</li>
                <li>{t('listen.steps.step2')}</li>
                <li>{t('listen.steps.step3')}</li>
                <li>{t('listen.steps.step4')}</li>
                <li>{t('listen.steps.step5')}</li>
                <li>{t('listen.steps.step6')}</li>
              </ol>
            </div>
          </details>
        </CardContent>
      </Card>
    </ElderLayout>
  );
}
