/**
 * RUKO Communication — Shared frontend call & WebRTC contracts (Module 03).
 */

export type CallStatus =
  | 'ringing'
  | 'connecting'
  | 'connected'
  | 'reconnecting'
  | 'declined'
  | 'cancelled'
  | 'missed'
  | 'ended'
  | 'failed';

export type ScreeningStatus =
  | 'familiar_contact'
  | 'unrecognized_caller'
  | 'caller_info_unavailable';

export interface CallRecord {
  id: string;
  caller_user_id: string;
  caller_username: string;
  caller_display_name: string;
  recipient_user_id: string;
  recipient_username: string;
  recipient_display_name: string;
  protection_session_id: string | null;
  status: CallStatus;
  screening_status: ScreeningStatus;
  matched_contact_name: string | null;
  matched_contact_relationship: string | null;
  caller_phone_last_four: string | null;
  caller_phone_unverified: boolean;
  protection_requested: boolean;
  created_at: string;
  started_at: string | null;
  ended_at: string | null;
}

export interface IceServerConfig {
  urls: string[];
  username?: string | null;
  credential?: string | null;
}

export interface IceConfigResponse {
  ice_servers: IceServerConfig[];
  stun_only_notice: string;
}

export interface WsEnvelope<T = Record<string, unknown>> {
  type: string;
  request_id?: string | null;
  call_id?: string | null;
  payload: T;
}

export type MediaConnectionState =
  | 'idle'
  | 'acquiring_media'
  | 'connecting'
  | 'connected'
  | 'reconnecting'
  | 'failed'
  | 'closed';

/**
 * Controlled integration boundary for Module 04 (transcription) and Module 08 (takeover).
 */
export interface CommunicationStreamBoundary {
  callId: string | null;
  protectionSessionId: string | null;
  protectionEnabled: boolean;
  mediaConnectionState: MediaConnectionState;
  localStream: MediaStream | null;
  remoteStream: MediaStream | null;
  getAudioSender: () => RTCRtpSender | null;
}
