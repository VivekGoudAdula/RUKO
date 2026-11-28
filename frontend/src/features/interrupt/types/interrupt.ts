export type InterventionSeverity = 'info' | 'elevated' | 'high';

export type InterventionState =
  | 'inactive'
  | 'monitoring'
  | 'caution'
  | 'high_risk'
  | 'intervention_pending'
  | 'intervention_playing'
  | 'intervention_acknowledged'
  | 'support_recommended'
  | 'monitoring_unavailable'
  | 'stopped';

export type PlaybackStatus = 'idle' | 'playing' | 'completed' | 'failed' | 'unavailable' | 'blocked';

export interface InterventionRequest {
  intervention_id: string;
  assessment_id: string;
  protection_session_id: string;
  call_id: string | null;
  session_generation: number;
  severity: InterventionSeverity;
  message_id: string;
  locale: string;
  recommended_action: string;
  priority: number;
  dedup_key: string;
  title: string;
  instruction: string;
  spoken_text: string;
  audio_url: string | null;
  explanation_codes: string[];
  state: InterventionState;
  created_at_ms: number;
}
