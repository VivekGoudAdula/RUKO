import { useEffect, useRef, useState, type ReactElement } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, RefreshCw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { VoiceActionButton, type VoiceActionState } from '@/components/safety/VoiceActionButton';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import { useAuth } from '@/features/auth/context/AuthContext';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';
import { apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type { ConsentState, ProtectionSession } from '@/types/api';
import { SpeechLanguageSelect } from '../components/SpeechLanguageSelect';
import { TranscriptPanel } from '../components/TranscriptPanel';
import { useVoiceMonitor } from '../hooks/useVoiceMonitor';
import { FamilySupportPanel } from '@/features/guardian/components/FamilySupportPanel';
import { InterventionPanel } from '@/features/interrupt/components/InterventionPanel';
import { useIntervention } from '@/features/interrupt/hooks/useIntervention';
import { createIncidentForSession } from '@/features/rescue/api/rescueApi';
import { LiveRiskPanel } from '@/features/sense/components/LiveRiskPanel';
import type { ModelReadiness, SpeechLanguage } from '../types/voice';

function defaultSpeechLang(locale?: string): SpeechLanguage {
  if (locale?.startsWith('hi')) return 'hi';
  if (locale?.startsWith('te')) return 'te';
  if (locale?.startsWith('ta')) return 'ta';
  if (locale?.startsWith('bn')) return 'bn';
  return 'auto';
}

/**
 * Standalone Mode B speakerphone protection screen (/protect/listen).
 * Uses a second-device ambient microphone to transcribe audible speakerphone calls.
 */
export function SpeakerphoneListenPage(): ReactElement {
  const { t } = useTranslation('voice');
  const navigate = useNavigate();
  const { user } = useAuth();
  const { features } = useProductFeatures();
  const interventionRef = useRef<((type: string, payload: Record<string, unknown>) => void) | null>(null);
  const {
    state,
    modelReadiness,
    segments,
    riskAssessment,
    senseStatus,
    latestGuardianEvent,
    backpressureCount,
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

  const buttonState: VoiceActionState = (() => {
    if (state === 'unavailable' || state === 'error') return 'warning';
    if (state === 'transcribing' || state === 'connecting' || state === 'initializing') {
      return 'processing';
    }
    if (state === 'listening' || state === 'speech_detected' || state === 'degraded') {
      return 'listening';
    }
    return 'idle';
  })();

  return (
    <ElderLayout wide title={t('listen.title')} backTo="/protect" backLabel={t('listen.backLabel')}>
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

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-5 space-y-5">
          <Card>
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-display text-lg font-semibold leading-snug text-text-primary">
                  {t('listen.setupTitle')}
                </h2>
                {modelReadiness && (
                  <Badge variant={modelReadiness.status === 'ready' ? 'success' : 'warning'}>
                    {t(`modelStatus.${modelReadiness.status}`, {
                      model: modelReadiness.model,
                    })}
                  </Badge>
                )}
              </div>
              <CardDescription>{t('listen.privacyNotice')}</CardDescription>
            </CardHeader>

            <CardContent className="space-y-4">
              <SpeechLanguageSelect
                id="listen-speech-language"
                value={language}
                onChange={setLanguage}
              />

              <div className="flex flex-col items-center gap-3 pt-1">
                <VoiceActionButton
                  label={isListening ? t('listen.stopButton') : t('listen.startButton')}
                  description={isListening ? t('listen.stopHint') : t('listen.startHint')}
                  state={buttonState}
                  disabled={hasConsent === false}
                  onActivate={() => {
                    void handleToggleMonitoring();
                  }}
                />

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

              <details className="rounded-lg border border-border bg-surface-muted/40 px-3.5 py-2.5 text-sm">
                <summary className="cursor-pointer font-medium text-text-primary">
                  {t('listen.secondDeviceTitle')}
                </summary>
                <div className="mt-2.5 space-y-2 text-xs text-text-secondary leading-relaxed">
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

          {features.aiCallerTakeover && (
            <Alert variant="warning" title={t('takeover:speakerphone.unavailableTitle')}>
              {t('takeover:speakerphone.unavailableBody')}
            </Alert>
          )}

          {lastSessionId && (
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
        </div>

        <div className="lg:col-span-7 space-y-5">
          <InterventionPanel
            intervention={intervention.activeIntervention}
            playbackStatus={intervention.playbackStatus}
            acknowledged={intervention.acknowledged}
            supportRecommended={intervention.supportRecommended}
            spokenEnabled={intervention.spokenEnabled}
            volume={intervention.volume}
            warningLocale={intervention.warningLocale}
            isSpeakerphoneMode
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
          <TranscriptPanel state={state} segments={segments} backpressureCount={backpressureCount} />
          {features.automaticFamilyAlerts && (
            <FamilySupportPanel
              protectionSessionId={sessionIdRef.current}
              incomingGuardianEvent={latestGuardianEvent}
            />
          )}
        </div>
      </div>
    </ElderLayout>
  );
}
