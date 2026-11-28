import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactElement,
  type ReactNode,
} from 'react';
import { useAuth } from '@/features/auth/context/AuthContext';
import { apiPatch } from '@/services/apiClient';
import { createCall, fetchIceConfig, getCall } from '../api/callsApi';
import {
  acquireMicrophoneStream,
  setStreamMuted,
  stopMediaStream,
} from '../services/mediaService';
import { PeerConnectionService } from '../services/peerConnectionService';
import { CommunicationWebSocketClient } from '../services/websocketClient';
import type {
  CallRecord,
  CommunicationStreamBoundary,
  IceServerConfig,
  MediaConnectionState,
  WsEnvelope,
} from '../types/call';

export interface CallContextValue extends CommunicationStreamBoundary {
  activeCall: CallRecord | null;
  incomingCall: CallRecord | null;
  wsConnected: boolean;
  muted: boolean;
  durationSeconds: number;
  error: string | null;
  consentRequiredForCall: boolean;
  autoplayBlocked: boolean;
  startCall: (recipientUsername: string, callerPhone?: string) => Promise<boolean>;
  answerCall: (protectionRequested: boolean) => Promise<void>;
  grantConsentAndAnswer: () => Promise<void>;
  declineCall: () => void;
  cancelCall: () => void;
  endCall: () => void;
  toggleMute: () => void;
  toggleProtection: (enabled: boolean) => void;
  clearError: () => void;
  attachRemoteAudioElement: (el: HTMLAudioElement | null) => void;
  retryAudioPlayback: () => Promise<void>;
}

const DEFAULT_CALL_CONTEXT: CallContextValue = {
  callId: null,
  protectionSessionId: null,
  protectionEnabled: false,
  mediaConnectionState: 'idle',
  localStream: null,
  remoteStream: null,
  getAudioSender: () => null,
  activeCall: null,
  incomingCall: null,
  wsConnected: false,
  muted: false,
  durationSeconds: 0,
  error: null,
  consentRequiredForCall: false,
  autoplayBlocked: false,
  startCall: () => Promise.resolve(false),
  answerCall: () => Promise.resolve(),
  grantConsentAndAnswer: () => Promise.resolve(),
  declineCall: () => undefined,
  cancelCall: () => undefined,
  endCall: () => undefined,
  toggleMute: () => undefined,
  toggleProtection: () => undefined,
  clearError: () => undefined,
  attachRemoteAudioElement: () => undefined,
  retryAudioPlayback: () => Promise.resolve(),
};

const CallContext = createContext<CallContextValue>(DEFAULT_CALL_CONTEXT);

const TERMINAL_STATUSES = new Set(['declined', 'cancelled', 'missed', 'ended', 'failed']);

/**
 * Application-level authenticated call provider managing WebSocket signaling,
 * native WebRTC peer connections, microphone lifecycle, and incoming-call state.
 */
export function CallProvider({
  children,
  onNavigateToCall,
}: {
  children: ReactNode;
  onNavigateToCall?: (callId: string) => void;
}): ReactElement {
  const { user } = useAuth();
  const wsRef = useRef<CommunicationWebSocketClient | null>(null);
  const pcRef = useRef<PeerConnectionService>(new PeerConnectionService());
  const localStreamRef = useRef<MediaStream | null>(null);
  const remoteStreamRef = useRef<MediaStream | null>(null);
  const audioElRef = useRef<HTMLAudioElement | null>(null);
  const iceServersRef = useRef<IceServerConfig[]>([{ urls: ['stun:stun.l.google.com:19302'] }]);

  const [wsConnected, setWsConnected] = useState(false);
  const [activeCall, setActiveCall] = useState<CallRecord | null>(null);
  const [incomingCall, setIncomingCall] = useState<CallRecord | null>(null);
  const [mediaConnectionState, setMediaConnectionState] = useState<MediaConnectionState>('idle');
  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  const [remoteStream, setRemoteStream] = useState<MediaStream | null>(null);
  const [muted, setMuted] = useState(false);
  const [durationSeconds, setDurationSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [consentRequiredForCall, setConsentRequiredForCall] = useState(false);
  const [autoplayBlocked, setAutoplayBlocked] = useState(false);

  const activeCallRef = useRef<CallRecord | null>(null);
  activeCallRef.current = activeCall;
  const userRef = useRef(user);
  userRef.current = user;

  const cleanupMediaAndPeer = useCallback(() => {
    pcRef.current.close();
    stopMediaStream(localStreamRef.current);
    localStreamRef.current = null;
    remoteStreamRef.current = null;
    setLocalStream(null);
    setRemoteStream(null);
    setMuted(false);
    setMediaConnectionState('idle');
    setAutoplayBlocked(false);
    if (audioElRef.current) {
      audioElRef.current.srcObject = null;
    }
  }, []);

  const attachRemoteAudioElement = useCallback((el: HTMLAudioElement | null) => {
    audioElRef.current = el;
    if (el && remoteStreamRef.current) {
      el.srcObject = remoteStreamRef.current;
      void el.play().catch(() => {
        setAutoplayBlocked(true);
      });
    }
  }, []);

  const retryAudioPlayback = useCallback(async () => {
    if (!audioElRef.current) return;
    try {
      await audioElRef.current.play();
      setAutoplayBlocked(false);
    } catch {
      setAutoplayBlocked(true);
    }
  }, []);

  const initPeerForCall = useCallback(
    async (callId: string): Promise<boolean> => {
      if (!localStreamRef.current) {
        try {
          setMediaConnectionState('acquiring_media');
          const stream = await acquireMicrophoneStream();
          localStreamRef.current = stream;
          setLocalStream(stream);
        } catch (err: unknown) {
          setError(err instanceof Error ? err.message : 'Microphone unavailable.');
          setMediaConnectionState('failed');
          return false;
        }
      }

      const iceRes = await fetchIceConfig();
      if (iceRes.ok && iceRes.data.ice_servers.length > 0) {
        iceServersRef.current = iceRes.data.ice_servers;
      }

      setMediaConnectionState('connecting');
      pcRef.current.init(iceServersRef.current, localStreamRef.current, {
        onIceCandidate: (candidate) => {
          wsRef.current?.send({
            type: 'call.ice_candidate',
            call_id: callId,
            payload: candidate as Record<string, unknown>,
          });
        },
        onRemoteStream: (stream) => {
          remoteStreamRef.current = stream;
          setRemoteStream(stream);
          if (audioElRef.current) {
            audioElRef.current.srcObject = stream;
            void audioElRef.current.play().catch(() => {
              setAutoplayBlocked(true);
            });
          }
        },
        onStateChange: (state) => {
          setMediaConnectionState(state);
        },
        onConnected: () => {
          wsRef.current?.send({
            type: 'call.connected',
            call_id: callId,
            payload: {},
          });
        },
      });
      return true;
    },
    [],
  );

  // Duration timer strictly tied to connected state.
  useEffect(() => {
    if (mediaConnectionState !== 'connected') {
      return;
    }
    const timer = window.setInterval(() => {
      setDurationSeconds((prev) => prev + 1);
    }, 1000);
    return () => {
      window.clearInterval(timer);
    };
  }, [mediaConnectionState]);

  // WebSocket lifecycle tied to authenticated user.
  useEffect(() => {
    if (!user) {
      wsRef.current?.disconnect();
      wsRef.current = null;
      cleanupMediaAndPeer();
      setActiveCall(null);
      setIncomingCall(null);
      setWsConnected(false);
      return;
    }

    const client = new CommunicationWebSocketClient();
    wsRef.current = client;

    const unsubStatus = client.onStatusChange((connected) => {
      setWsConnected(connected);
    });

    const unsubMsg = client.onMessage((envelope: WsEnvelope) => {
      const payload = envelope.payload as unknown as CallRecord;

      if (envelope.type === 'call.incoming') {
        setIncomingCall(payload);
        setConsentRequiredForCall(false);
        setError(null);
        return;
      }

      if (envelope.type === 'call.accepted') {
        setIncomingCall(null);
        setConsentRequiredForCall(false);
        setActiveCall(payload);
        setDurationSeconds(0);

        const currentUser = userRef.current;
        if (!currentUser) return;

        void (async () => {
          const ok = await initPeerForCall(payload.id);
          if (!ok) {
            wsRef.current?.send({ type: 'call.end', call_id: payload.id, payload: {} });
            return;
          }
          if (currentUser.id === payload.caller_user_id) {
            const offer = await pcRef.current.createOffer();
            wsRef.current?.send({
              type: 'call.offer',
              call_id: payload.id,
              payload: offer as unknown as Record<string, unknown>,
            });
          } else if (onNavigateToCall) {
            onNavigateToCall(payload.id);
          }
        })();
        return;
      }

      if (envelope.type === 'call.offer') {
        const callId = envelope.call_id;
        if (!callId) return;
        const sdp = envelope.payload as unknown as RTCSessionDescriptionInit;
        void (async () => {
          if (mediaConnectionState === 'idle' && !localStreamRef.current) {
            await initPeerForCall(callId);
          }
          const answer = await pcRef.current.acceptOfferAndCreateAnswer(sdp);
          wsRef.current?.send({
            type: 'call.answer',
            call_id: callId,
            payload: answer as unknown as Record<string, unknown>,
          });
        })();
        return;
      }

      if (envelope.type === 'call.answer') {
        const sdp = envelope.payload as unknown as RTCSessionDescriptionInit;
        void pcRef.current.applyAnswer(sdp);
        return;
      }

      if (envelope.type === 'call.ice_candidate') {
        const candidate = envelope.payload as unknown as RTCIceCandidateInit;
        void pcRef.current.addIceCandidate(candidate);
        return;
      }

      if (envelope.type === 'call.connected' || envelope.type === 'call.protection_changed') {
        setActiveCall(payload);
        return;
      }

      if (envelope.type === 'call.ended') {
        if (incomingCall?.id === payload.id || activeCallRef.current?.id === payload.id) {
          setIncomingCall(null);
          setActiveCall(payload);
          cleanupMediaAndPeer();
        }
        return;
      }

      if (envelope.type === 'call.error') {
        const errPayload = envelope.payload as { code?: string; message?: string };
        if (errPayload.code === 'CONSENT_REQUIRED') {
          setConsentRequiredForCall(true);
          cleanupMediaAndPeer();
        }
        setError(errPayload.message ?? 'Communication error.');
      }
    });

    client.connect();

    const handleBeforeUnload = (): void => {
      const current = activeCallRef.current;
      if (current && !TERMINAL_STATUSES.has(current.status)) {
        const evType = current.status === 'ringing' ? 'call.cancel' : 'call.end';
        client.send({ type: evType, call_id: current.id, payload: {} });
      }
      cleanupMediaAndPeer();
    };
    window.addEventListener('beforeunload', handleBeforeUnload);

    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
      unsubStatus();
      unsubMsg();
      client.disconnect();
      cleanupMediaAndPeer();
    };
  }, [user, cleanupMediaAndPeer, initPeerForCall, onNavigateToCall, incomingCall?.id, mediaConnectionState]);

  const startCall = useCallback(
    async (recipientUsername: string, callerPhone?: string): Promise<boolean> => {
      setError(null);
      setDurationSeconds(0);
      try {
        const stream = await acquireMicrophoneStream();
        localStreamRef.current = stream;
        setLocalStream(stream);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Microphone access failed.');
        return false;
      }

      const res = await createCall(recipientUsername, callerPhone);
      if (!res.ok) {
        cleanupMediaAndPeer();
        setError(res.error);
        return false;
      }
      setActiveCall(res.data);
      return true;
    },
    [cleanupMediaAndPeer],
  );

  const answerCall = useCallback(
    async (protectionRequested: boolean): Promise<void> => {
      const target = incomingCall;
      if (!target) return;
      setError(null);
      setConsentRequiredForCall(false);
      try {
        const stream = await acquireMicrophoneStream();
        localStreamRef.current = stream;
        setLocalStream(stream);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Microphone access failed.');
        return;
      }
      wsRef.current?.send({
        type: 'call.accept',
        call_id: target.id,
        payload: { protection_requested: protectionRequested },
      });
    },
    [incomingCall],
  );

  const grantConsentAndAnswer = useCallback(async (): Promise<void> => {
    setError(null);
    const res = await apiPatch('/consents/protection_monitoring', {
      granted: true,
      policy_version: 'prototype-v1',
    });
    if (!res.ok) {
      setError(res.error);
      return;
    }
    setConsentRequiredForCall(false);
    await answerCall(true);
  }, [answerCall]);

  const declineCall = useCallback((): void => {
    const target = incomingCall;
    if (!target) return;
    wsRef.current?.send({ type: 'call.reject', call_id: target.id, payload: {} });
    setIncomingCall(null);
    setConsentRequiredForCall(false);
    cleanupMediaAndPeer();
  }, [incomingCall, cleanupMediaAndPeer]);

  const cancelCall = useCallback((): void => {
    const current = activeCallRef.current;
    if (!current) return;
    wsRef.current?.send({ type: 'call.cancel', call_id: current.id, payload: {} });
    cleanupMediaAndPeer();
  }, [cleanupMediaAndPeer]);

  const endCall = useCallback((): void => {
    const current = activeCallRef.current;
    if (!current) return;
    if (current.status === 'ringing' && userRef.current?.id === current.caller_user_id) {
      wsRef.current?.send({ type: 'call.cancel', call_id: current.id, payload: {} });
    } else {
      wsRef.current?.send({ type: 'call.end', call_id: current.id, payload: {} });
    }
    cleanupMediaAndPeer();
  }, [cleanupMediaAndPeer]);

  const toggleMute = useCallback((): void => {
    setMuted((prev) => {
      const next = !prev;
      setStreamMuted(localStreamRef.current, next);
      return next;
    });
  }, []);

  const toggleProtection = useCallback((enabled: boolean): void => {
    const current = activeCallRef.current;
    if (!current) return;
    wsRef.current?.send({
      type: 'call.protection_changed',
      call_id: current.id,
      payload: { protection_requested: enabled },
    });
  }, []);

  const getAudioSender = useCallback((): RTCRtpSender | null => {
    return pcRef.current.getAudioSender();
  }, []);

  const clearError = useCallback((): void => {
    setError(null);
  }, []);

  // Expose getCall helper for direct /call/:callId refresh if needed.
  useEffect(() => {
    if (!activeCall && user) {
      void getCall;
    }
  }, [activeCall, user]);

  const value = useMemo<CallContextValue>(
    () => ({
      callId: activeCall?.id ?? null,
      protectionSessionId: activeCall?.protection_session_id ?? null,
      protectionEnabled: Boolean(activeCall?.protection_requested),
      mediaConnectionState,
      localStream,
      remoteStream,
      getAudioSender,
      activeCall,
      incomingCall,
      wsConnected,
      muted,
      durationSeconds,
      error,
      consentRequiredForCall,
      autoplayBlocked,
      startCall,
      answerCall,
      grantConsentAndAnswer,
      declineCall,
      cancelCall,
      endCall,
      toggleMute,
      toggleProtection,
      clearError,
      attachRemoteAudioElement,
      retryAudioPlayback,
    }),
    [
      activeCall,
      incomingCall,
      wsConnected,
      mediaConnectionState,
      localStream,
      remoteStream,
      getAudioSender,
      muted,
      durationSeconds,
      error,
      consentRequiredForCall,
      autoplayBlocked,
      startCall,
      answerCall,
      grantConsentAndAnswer,
      declineCall,
      cancelCall,
      endCall,
      toggleMute,
      toggleProtection,
      clearError,
      attachRemoteAudioElement,
      retryAudioPlayback,
    ],
  );

  return <CallContext.Provider value={value}>{children}</CallContext.Provider>;
}

/** Access real-time WebRTC call state, controls, and Module 04/08 stream boundaries. */
// eslint-disable-next-line react-refresh/only-export-components
export function useCall(): CallContextValue {
  return useContext(CallContext);
}
