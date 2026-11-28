import { useCallback, useEffect, useRef, useState } from 'react';
import { SpeechSynthesisFallbackService } from '../services/speechService';
import { WarningAudioService } from '../services/warningAudioService';
import type { InterventionRequest, PlaybackStatus } from '../types/interrupt';

export interface UseInterventionOptions {
  sendClientEvent: (payload: Record<string, unknown>) => void;
  onPlaybackActiveChange?: (active: boolean) => void;
  initialLocale?: string;
}

/**
 * Manages Ruko Interrupt playback, layered audio fallback, autoplay unlock,
 * feedback-loop gating, and user controls without duplicating backend policy.
 */
export function useIntervention({
  sendClientEvent,
  onPlaybackActiveChange,
  initialLocale = 'en-IN',
}: UseInterventionOptions) {
  const [activeIntervention, setActiveIntervention] = useState<InterventionRequest | null>(null);
  const [playbackStatus, setPlaybackStatus] = useState<PlaybackStatus>('idle');
  const [acknowledged, setAcknowledged] = useState(false);
  const [supportRecommended, setSupportRecommended] = useState(false);
  const [spokenEnabled, setSpokenEnabled] = useState(true);
  const [volume, setVolume] = useState(0.9);
  const [warningLocale, setWarningLocaleState] = useState(initialLocale);

  const audioRef = useRef<WarningAudioService>(new WarningAudioService());
  const speechRef = useRef<SpeechSynthesisFallbackService>(new SpeechSynthesisFallbackService());
  const activeRef = useRef<InterventionRequest | null>(null);
  const tailTimerRef = useRef<number | null>(null);

  const setPlaybackGating = useCallback(
    (active: boolean) => {
      if (tailTimerRef.current !== null) {
        window.clearTimeout(tailTimerRef.current);
        tailTimerRef.current = null;
      }
      if (active) {
        onPlaybackActiveChange?.(true);
      } else {
        // 400ms echo tail guard before resuming ambient microphone submission.
        tailTimerRef.current = window.setTimeout(() => {
          onPlaybackActiveChange?.(false);
          tailTimerRef.current = null;
        }, 400);
      }
    },
    [onPlaybackActiveChange],
  );

  const stopPlayback = useCallback(
    (notifyBackend = true) => {
      audioRef.current.stop();
      speechRef.current.stop();
      setPlaybackGating(false);
      setPlaybackStatus((prev) => (prev === 'playing' ? 'idle' : prev));
      if (notifyBackend && activeRef.current) {
        sendClientEvent({
          type: 'intervention.cancelled',
          intervention_id: activeRef.current.intervention_id,
          reason: 'user_stopped_warning',
        });
      }
    },
    [sendClientEvent, setPlaybackGating],
  );

  const playIntervention = useCallback(
    (req: InterventionRequest) => {
      if (!spokenEnabled) {
        setPlaybackStatus('idle');
        return;
      }

      const finish = () => {
        setPlaybackStatus('completed');
        setPlaybackGating(false);
        sendClientEvent({
          type: 'intervention.completed',
          intervention_id: req.intervention_id,
        });
      };

      const fail = (reason: string, blocked = false) => {
        setPlaybackStatus(blocked ? 'blocked' : 'unavailable');
        setPlaybackGating(false);
        sendClientEvent({
          type: 'intervention.failed',
          intervention_id: req.intervention_id,
          reason,
        });
      };

      const start = () => {
        setPlaybackStatus('playing');
        setPlaybackGating(true);
        sendClientEvent({
          type: 'intervention.playing',
          intervention_id: req.intervention_id,
        });
      };

      const trySpeechFallback = () => {
        speechRef.current.speak(req.spoken_text, req.locale, {
          volume,
          onStart: start,
          onEnd: finish,
          onError: (reason) => {
            fail(reason, false);
          },
        });
      };

      if (req.audio_url) {
        audioRef.current.playUrl(req.audio_url, {
          volume,
          onStart: start,
          onEnd: finish,
          onError: (reason, blocked) => {
            if (blocked) {
              fail(reason, true);
            } else {
              trySpeechFallback();
            }
          },
        });
      } else {
        trySpeechFallback();
      }
    },
    [sendClientEvent, setPlaybackGating, spokenEnabled, volume],
  );

  const handleServerInterventionEvent = useCallback(
    (type: string, payload: Record<string, unknown>) => {
      if (type === 'intervention.requested') {
        const req = payload as unknown as InterventionRequest;
        activeRef.current = req;
        setActiveIntervention(req);
        setAcknowledged(false);
        playIntervention(req);
      } else if (type === 'intervention.cancelled') {
        audioRef.current.stop();
        speechRef.current.stop();
        setPlaybackGating(false);
        activeRef.current = null;
        setActiveIntervention(null);
        setPlaybackStatus('idle');
      } else if (type === 'intervention.support_recommended') {
        setSupportRecommended(true);
      }
    },
    [playIntervention, setPlaybackGating],
  );

  const enableSpokenAudio = useCallback(async () => {
    const ok = await audioRef.current.unlockAudio();
    if (ok && activeRef.current && playbackStatus === 'blocked') {
      playIntervention(activeRef.current);
    }
  }, [playIntervention, playbackStatus]);

  const acknowledgeWarning = useCallback(() => {
    if (!activeRef.current) return;
    stopPlayback(false);
    setAcknowledged(true);
    sendClientEvent({
      type: 'intervention.acknowledged',
      intervention_id: activeRef.current.intervention_id,
    });
  }, [sendClientEvent, stopPlayback]);

  const repeatWarning = useCallback(() => {
    if (!activeRef.current) return;
    sendClientEvent({
      type: 'intervention.repeat',
      intervention_id: activeRef.current.intervention_id,
    });
  }, [sendClientEvent]);

  const toggleSpoken = useCallback(
    (enabled: boolean) => {
      setSpokenEnabled(enabled);
      if (!enabled) {
        stopPlayback(true);
      }
      sendClientEvent({ type: 'intervention.toggle_spoken', enabled });
    },
    [sendClientEvent, stopPlayback],
  );

  const setWarningLocale = useCallback(
    (locale: string) => {
      setWarningLocaleState(locale);
      sendClientEvent({ type: 'intervention.set_language', locale });
    },
    [sendClientEvent],
  );

  const resetInterventionState = useCallback(() => {
    stopPlayback(false);
    activeRef.current = null;
    setActiveIntervention(null);
    setAcknowledged(false);
    setSupportRecommended(false);
    setPlaybackStatus('idle');
  }, [stopPlayback]);

  useEffect(() => {
    const audio = audioRef.current;
    const speech = speechRef.current;
    return () => {
      if (tailTimerRef.current !== null) {
        window.clearTimeout(tailTimerRef.current);
      }
      audio.stop();
      speech.stop();
    };
  }, []);

  return {
    activeIntervention,
    playbackStatus,
    acknowledged,
    supportRecommended,
    spokenEnabled,
    volume,
    warningLocale,
    setVolume,
    setWarningLocale,
    toggleSpoken,
    enableSpokenAudio,
    acknowledgeWarning,
    repeatWarning,
    stopPlayback,
    handleServerInterventionEvent,
    resetInterventionState,
  };
}
