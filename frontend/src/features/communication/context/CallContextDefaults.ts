import type { CallRecord, CommunicationStreamBoundary } from '../types/call';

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

export const DEFAULT_CALL_CONTEXT: CallContextValue = {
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
