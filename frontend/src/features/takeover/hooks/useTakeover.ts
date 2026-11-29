import { useCallback, useEffect, useRef, useState } from 'react';
import { authorizeTakeover, cancelTakeover } from '../api/takeoverApi';
import { OutgoingAudioReplacementService } from '../services/outgoingAudioService';
import type {
  TakeoverResponsePayload,
  TakeoverScope,
  TakeoverState,
} from '../types/takeover';

export interface UseTakeoverOptions {
  callId: string | null;
  getAudioSender: () => RTCRtpSender | null;
  sendClientEvent: (payload: Record<string, unknown>) => void;
  endCall: () => void;
  defaultLocale?: string;
}

/**
 * Orchestrates authorized WebRTC outgoing track replacement, restricted
 * assistant speech playback, countdown, cancellation, and safe restoration.
 */
export function useTakeover({
  callId,
  getAudioSender,
  sendClientEvent,
  endCall,
  defaultLocale = 'en-IN',
}: UseTakeoverOptions) {
  const [state, setState] = useState<TakeoverState>('available');
  const [takeoverId, setTakeoverId] = useState<string | null>(null);
  const [scope, setScope] = useState<TakeoverScope>('speak_only');
  const [activeSpokenText, setActiveSpokenText] = useState<string | null>(null);
  const [micIsolated, setMicIsolated] = useState(false);
  const [trackReplaced, setTrackReplaced] = useState(false);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  const audioSvcRef = useRef(new OutgoingAudioReplacementService());
  const takeoverIdRef = useRef<string | null>(null);
  takeoverIdRef.current = takeoverId;

  useEffect(() => {
    if (remainingSeconds <= 0) return;
    const timer = window.setInterval(() => {
      setRemainingSeconds((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => {
      window.clearInterval(timer);
    };
  }, [remainingSeconds]);

  const performRestore = useCallback(
    async (nextState: TakeoverState) => {
      setState('restoring');
      const res = await audioSvcRef.current.restoreOriginalTrack(getAudioSender());
      setMicIsolated(false);
      setTrackReplaced(false);
      setActiveSpokenText(null);
      setRemainingSeconds(0);
      if (res.restored) {
        if (takeoverIdRef.current) {
          sendClientEvent({ type: 'takeover.restored', takeover_id: takeoverIdRef.current });
        }
        setState(nextState);
      } else {
        setError(res.error ?? 'Microphone restoration failed; keeping microphone muted.');
        if (takeoverIdRef.current) {
          sendClientEvent({
            type: 'takeover.restore_failed',
            takeover_id: takeoverIdRef.current,
            reason: res.error ?? 'restore_failed',
          });
        }
        setState('failed');
      }
    },
    [getAudioSender, sendClientEvent],
  );

  const startAuthorizedTakeover = useCallback(
    async (chosenScope: TakeoverScope, locale = defaultLocale) => {
      if (!callId) return;
      setError(null);
      setDialogOpen(false);
      setState('preparing');

      const authRes = await authorizeTakeover(callId, chosenScope, locale);
      if (!authRes.ok || !authRes.data.takeover_id) {
        setError(authRes.ok ? 'Takeover authorization unavailable.' : authRes.error);
        setState('failed');
        return;
      }

      const tid = authRes.data.takeover_id;
      setTakeoverId(tid);
      setScope(chosenScope);
      setRemainingSeconds(authRes.data.remaining_seconds || 30);

      const replaceRes = await audioSvcRef.current.replaceOutgoingTrack(getAudioSender());
      if (!replaceRes.ok) {
        setError(replaceRes.error ?? 'Outgoing track replacement failed.');
        sendClientEvent({
          type: 'takeover.track_replace_failed',
          takeover_id: tid,
          reason: replaceRes.error ?? 'replace_failed',
        });
        setState('failed');
        return;
      }

      setMicIsolated(true);
      setTrackReplaced(true);
      setState('active');
      sendClientEvent({ type: 'takeover.track_replaced', takeover_id: tid });
    },
    [callId, defaultLocale, getAudioSender, sendClientEvent],
  );

  const cancelAndRestore = useCallback(async () => {
    audioSvcRef.current.stopCurrentResponse();
    if (takeoverIdRef.current) {
      sendClientEvent({
        type: 'takeover.cancel',
        takeover_id: takeoverIdRef.current,
        reason: 'user_cancelled',
      });
    }
    if (callId) {
      void cancelTakeover(callId);
    }
    await performRestore('cancelled');
  }, [callId, performRestore, sendClientEvent]);

  const handleServerTakeoverEvent = useCallback(
    (evType: string, payload: Record<string, unknown>) => {
      if (evType === 'takeover.response_requested') {
        const resPayload = payload as unknown as TakeoverResponsePayload;
        if (!audioSvcRef.current.isTrackReplaced() || !resPayload.audio_url) {
          return;
        }
        setActiveSpokenText(resPayload.spoken_text);
        void audioSvcRef.current.playResponseUrl(resPayload.audio_url, {
          monitorLocally: true,
          onStart: () => {
            setState('speaking');
            sendClientEvent({
              type: 'takeover.response_playing',
              takeover_id: resPayload.takeover_id,
              response_id: resPayload.response_id,
            });
          },
          onEnd: () => {
            setState('active');
            sendClientEvent({
              type: 'takeover.response_completed',
              takeover_id: resPayload.takeover_id,
              response_id: resPayload.response_id,
            });
          },
          onError: (reason) => {
            setError(reason);
            sendClientEvent({
              type: 'takeover.response_completed',
              takeover_id: resPayload.takeover_id,
              response_id: resPayload.response_id,
            });
          },
        });
      } else if (evType === 'takeover.disengage_requested') {
        const autoEnd = Boolean(payload.auto_end_call);
        void performRestore('completed').then(() => {
          if (autoEnd) {
            endCall();
          }
        });
      } else if (evType === 'takeover.cancelled' || evType === 'takeover.failed') {
        if (audioSvcRef.current.isTrackReplaced()) {
          void performRestore(evType === 'takeover.cancelled' ? 'cancelled' : 'failed');
        }
      }
    },
    [endCall, performRestore, sendClientEvent],
  );

  useEffect(() => {
    const svc = audioSvcRef.current;
    return () => {
      svc.stopCurrentResponse();
      if (svc.isTrackReplaced()) {
        void svc.restoreOriginalTrack(getAudioSender());
      }
    };
  }, [getAudioSender]);

  return {
    state,
    scope,
    dialogOpen,
    setDialogOpen,
    activeSpokenText,
    micIsolated,
    trackReplaced,
    remainingSeconds,
    error,
    startAuthorizedTakeover,
    cancelAndRestore,
    handleServerTakeoverEvent,
  };
}
