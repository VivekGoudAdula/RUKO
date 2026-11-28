export type SenseRiskLevel = 'low' | 'elevated' | 'high' | 'uncertain' | 'unavailable';

export interface SignalEvidence {
  signal: string;
  matched_text: string;
  segment_id: string;
  speaker: string;
  language: string;
  start_ms: number;
  end_ms: number;
  strength: 'weak' | 'moderate' | 'strong';
  method: string;
  negated_or_educational: boolean;
}

export interface RiskAssessment {
  assessment_id: string;
  protection_session_id: string;
  call_id: string | null;
  risk_score: number;
  risk_level: SenseRiskLevel;
  suspected_category: string;
  signals: string[];
  evidence: SignalEvidence[];
  analysis_quality: 'usable' | 'limited' | 'degraded' | 'insufficient';
  speaker_attribution: 'caller' | 'elder' | 'mixed' | 'unknown';
  recommended_action: string;
  explanation: string;
  explanation_codes: string[];
  identity_verified: boolean;
  engine_version: string;
  processing_latency_ms: number;
}

export interface SenseStatus {
  status: 'available' | 'initializing' | 'degraded' | 'unavailable';
  engine_version: string;
  classifier_loaded: boolean;
  semantic_available: boolean;
  semantic_reason?: string | null;
  active_sessions: number;
}
