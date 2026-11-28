/**
 * RUKO Voice — Shared audio capture, STT, and transcript contracts (Module 04).
 */

export type AudioSourceType = 'webrtc_remote' | 'webrtc_local' | 'ambient_microphone';

export type SpeechLanguage = 'auto' | 'en' | 'hi' | 'te' | 'ta' | 'bn';

export type VoicePipelineState =
  | 'idle'
  | 'initializing'
  | 'requesting_permission'
  | 'connecting'
  | 'listening'
  | 'speech_detected'
  | 'transcribing'
  | 'degraded'
  | 'unavailable'
  | 'error'
  | 'stopped';

export interface TranscriptSegment {
  segment_id: string;
  protection_session_id: string;
  call_id: string | null;
  source: AudioSourceType;
  speaker: 'caller' | 'elder' | 'mixed';
  text: string;
  language: string | null;
  language_probability: number | null;
  start_ms: number;
  end_ms: number;
  quality: 'usable' | 'low_confidence' | 'uncertain';
  is_final: boolean;
  processing_latency_ms: number;
  vad_mode: string;
}

export interface ModelReadiness {
  status: 'uninitialized' | 'initializing' | 'ready' | 'unavailable';
  model: string;
  device: string;
  compute_type: string;
  vad_available: boolean;
  error: string | null;
}
