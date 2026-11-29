import { useCallback, useEffect, useRef, useState } from 'react';
import { acquireMicrophoneStream, stopMediaStream } from '@/features/communication/services/mediaService';
import type { RiskAssessment, SenseStatus } from '@/features/sense/types/sense';
import { apiGet } from '@/services/apiClient';
import { AudioCaptureController } from '../services/audioCapture';
import { AudioStreamSocket } from '../services/audioSocket';
import type {
  AudioSourceType,
  ModelReadiness,
  SpeechLanguage,
  TranscriptSegment,
  VoicePipelineState,
} from '../types/voice';

export interface StartVoiceMonitorOptions {
  protectionSessionId: string;
  source: AudioSourceType;
  callId?: string | null;
  stream?: MediaStream | null;
}

/**
 * Reusable voice monitoring hook supporting both WebRTC remote/local streams
 * and standalone ambient microphone capture for speakerphone calls.
 */
export function useVoiceMonitor(
  initialLanguage: SpeechLanguage = 'auto',
  onInterventionEvent?: (type: string, payload: Record<string, unknown>) => void,
  onTakeoverEvent?: (type: string, payload: Record<string, unknown>) => void,
) {
  const [state, setState] = useState<VoicePipelineState>('idle');
  const [modelReadiness, setModelReadiness] = useState<ModelReadiness | null>(null);
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
  const [senseStatus, setSenseStatus] = useState<SenseStatus | null>(null);
  const [latestGuardianEvent, setLatestGuardianEvent] = useState<{
    type: string;
    payload: Record<string, unknown>;
  } | null>(null);
  const [backpressureCount, setBackpressureCount] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [language, setLanguageState] = useState<SpeechLanguage>(initialLanguage);

  const captureRef = useRef<AudioCaptureController>(new AudioCaptureController());
  const socketRef = useRef<AudioStreamSocket>(new AudioStreamSocket());
  const ownedMicStreamRef = useRef<MediaStream | null>(null);
  const echoGateRef = useRef(false);
  const activeSourceRef = useRef<AudioSourceType | null>(null);
  const intentionalStopRef = useRef(false);
  const onInterventionRef = useRef(onInterventionEvent);
  onInterventionRef.current = onInterventionEvent;
  const onTakeoverRef = useRef(onTakeoverEvent);
  onTakeoverRef.current = onTakeoverEvent;
  const languageRef = useRef<SpeechLanguage>(initialLanguage);
  languageRef.current = language;

  const refreshModelReadiness = useCallback(async (): Promise<ModelReadiness | null> => {
    const res = await apiGet<ModelReadiness>('/voice/status');
    if (res.ok) {
      setModelReadiness(res.data);
      return res.data;
    }
    return null;
  }, []);

  const stopMonitoring = useCallback(() => {
    intentionalStopRef.current = true;
    captureRef.current.stop();
    socketRef.current.disconnect();
    stopMediaStream(ownedMicStreamRef.current);
    ownedMicStreamRef.current = null;
    setRiskAssessment(null);
    setState((prev) => (prev === 'idle' ? 'idle' : 'stopped'));
  }, []);

  const setLanguage = useCallback((next: SpeechLanguage) => {
    setLanguageState(next);
    socketRef.current.setLanguage(next);
  }, []);

  const startMonitoring = useCallback(
    async (opts: StartVoiceMonitorOptions): Promise<boolean> => {
      stopMonitoring();
      intentionalStopRef.current = false;
      setError(null);
      setBackpressureCount(0);

      let targetStream = opts.stream ?? null;
      if (opts.source === 'ambient_microphone') {
        setState('requesting_permission');
        try {
          targetStream = await acquireMicrophoneStream();
          ownedMicStreamRef.current = targetStream;
        } catch (err: unknown) {
          setError(err instanceof Error ? err.message : 'Microphone unavailable.');
          setState('error');
          return false;
        }
      }

      if (!targetStream) {
        setError('Audio stream is not available yet.');
        setState('unavailable');
        return false;
      }

      setState('connecting');
      const readiness = await refreshModelReadiness();
      if (readiness?.status === 'unavailable') {
        setError(readiness.error ?? 'Local speech model is unavailable.');
        setState('unavailable');
        stopMediaStream(ownedMicStreamRef.current);
        ownedMicStreamRef.current = null;
        return false;
      }

      const streamToCapture = targetStream;
      activeSourceRef.current = opts.source;
      socketRef.current.connect(
        opts.protectionSessionId,
        {
          source: opts.source,
          callId: opts.callId ?? null,
          language: languageRef.current,
        },
        {
          onReady: ({ model_status, vad_mode }) => {
            if (model_status === 'initializing') {
              setState('initializing');
            } else if (vad_mode === 'degraded_fixed_window') {
              setState('degraded');
            } else {
              setState('listening');
            }
            void captureRef.current
              .start(streamToCapture, (buf) => {
                if (
                  (activeSourceRef.current === 'ambient_microphone' ||
                    activeSourceRef.current === 'webrtc_local') &&
                  echoGateRef.current
                ) {
                  return;
                }
                socketRef.current.sendPcmFrame(buf);
              })
              .catch((err: unknown) => {
                setError(err instanceof Error ? err.message : 'AudioWorklet capture failed.');
                setState('error');
              });
          },
          onStatus: (nextStatus, vadMode) => {
            if (vadMode === 'degraded_fixed_window' && nextStatus === 'listening') {
              setState('degraded');
            } else {
              setState(nextStatus);
            }
          },
          onTranscript: (seg) => {
            setSegments((prev) => [...prev.slice(-49), seg]);
          },
          onRiskAssessment: (assessment) => {
            setRiskAssessment(assessment);
          },
          onSenseStatus: (nextSenseStatus) => {
            setSenseStatus(nextSenseStatus);
          },
          onInterventionEvent: (evType, payload) => {
            onInterventionRef.current?.(evType, payload);
          },
          onGuardianEvent: (evType, payload) => {
            setLatestGuardianEvent({ type: evType, payload });
          },
          onTakeoverEvent: (evType, payload) => {
            onTakeoverRef.current?.(evType, payload);
          },
          onBackpressure: () => {
            setBackpressureCount((c) => c + 1);
          },
          onError: (msg) => {
            setError(msg);
            setState('error');
          },
          onClose: () => {
            captureRef.current.stop();
            stopMediaStream(ownedMicStreamRef.current);
            ownedMicStreamRef.current = null;
            if (!intentionalStopRef.current) {
              setError('Audio monitoring connection disconnected.');
              setState('unavailable');
            }
          },
        },
      );
      return true;
    },
    [refreshModelReadiness, stopMonitoring],
  );

  const clearSegments = useCallback(() => {
    setSegments([]);
    setRiskAssessment(null);
  }, []);

  const sendClientEvent = useCallback((payload: Record<string, unknown>) => {
    socketRef.current.sendJson(payload);
  }, []);

  const setEchoPlaybackGate = useCallback((active: boolean) => {
    echoGateRef.current = active;
    if (activeSourceRef.current === 'ambient_microphone') {
      socketRef.current.sendJson({ type: active ? 'audio.pause' : 'audio.resume' });
    }
  }, []);

  useEffect(() => {
    return () => {
      stopMonitoring();
    };
  }, [stopMonitoring]);

  return {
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
    clearSegments,
    sendClientEvent,
    setEchoPlaybackGate,
  };
}
