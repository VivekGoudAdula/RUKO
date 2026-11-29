export type YesNoUnknown = 'yes' | 'no' | 'unknown' | 'not_provided';

export interface IncidentReport {
  id: string;
  incident_id: string;
  complainant_name: string;
  contact_details: string;
  location_city_state: string;
  caller_claimed_identity: string;
  caller_phone_manual: string;
  user_description: string;
  money_requested: YesNoUnknown;
  money_transferred: YesNoUnknown;
  confirmed_loss_amount: string;
  transaction_reference: string;
  official_ack_number: string;
  additional_notes: string;
  complaint_narrative: string;
  report_version: number;
  review_status: 'draft' | 'reviewed';
  reviewed_at: string | null;
  last_exported_at: string | null;
  updated_at: string;
}

export interface Incident {
  id: string;
  elder_id: string;
  protection_session_id: string;
  call_id: string | null;
  incident_category: string;
  peak_risk_score: number;
  peak_risk_level: string;
  source_mode: string;
  lifecycle_state: string;
  signal_codes: string[];
  protective_actions: string[];
  caller_identity_verified: boolean;
  started_at: string;
  ended_at: string | null;
  created_at: string;
  updated_at: string;
  report: IncidentReport | null;
}

export interface IncidentEvidenceItem {
  id: string;
  incident_id: string;
  source_event_id: string;
  evidence_type: string;
  redacted_content: string;
  signal_category: string;
  speaker_attribution: string;
  recognition_uncertainty: string;
  included: boolean;
  occurred_at: string;
}
