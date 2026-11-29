export type TakeoverScope = 'speak_only' | 'speak_and_end_call';

export type TakeoverState =
  | 'unavailable'
  | 'available'
  | 'authorization_pending'
  | 'authorized'
  | 'preparing'
  | 'active'
  | 'speaking'
  | 'disengaging'
  | 'restoring'
  | 'completed'
  | 'cancelled'
  | 'failed';

export interface TakeoverSessionSnapshot {
  takeover_id: string | null;
  call_id: string;
  protection_session_id: string;
  session_generation: number;
  scope: TakeoverScope | null;
  state: TakeoverState;
  locale: string;
  contextual_responses_used: number;
  max_contextual_responses: number;
  remaining_seconds: number;
  eligible: boolean;
  ineligible_reason: string | null;
}

export interface TakeoverResponsePayload {
  takeover_id: string;
  call_id: string;
  protection_session_id: string;
  session_generation: number;
  scope: TakeoverScope;
  state: TakeoverState;
  response_id: string;
  intent: string;
  locale: string;
  spoken_text: string;
  audio_url: string | null;
  dedup_key: string;
  timestamp_ms: number;
}
