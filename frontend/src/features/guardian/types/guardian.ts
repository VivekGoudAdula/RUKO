export type DeliveryState =
  | 'pending'
  | 'sent'
  | 'delivered'
  | 'acknowledged'
  | 'expired'
  | 'cancelled'
  | 'failed';

export type SafetyCheckState =
  | 'not_requested'
  | 'requested'
  | 'elder_responded_safe'
  | 'elder_responded_need_help'
  | 'elder_responded_unsure'
  | 'expired'
  | 'cancelled';

export interface GuardianAlert {
  alert_id: string;
  protection_session_id: string;
  call_id: string | null;
  elder_id: string;
  elder_display_name: string;
  severity: string;
  suspected_category: string;
  signals: string[];
  explanation_codes: string[];
  summary: string;
  recommended_action: string;
  trigger_type: string;
  created_at: string;
  expires_at: string;
  delivery_state: DeliveryState;
  safety_check_state: SafetyCheckState;
  latest_safety_check_id: string | null;
  identity_verified: boolean;
}

export interface TimelineEvent {
  id: string;
  alert_id: string | null;
  protection_session_id: string;
  event_type: string;
  summary_code: string;
  detail_code: string | null;
  created_at: string;
}

export interface SafetyCheck {
  check_id: string;
  alert_id: string | null;
  protection_session_id: string;
  requesting_guardian_id: string;
  requesting_guardian_name: string;
  elder_id: string;
  state: SafetyCheckState;
  requested_at: string;
  responded_at: string | null;
  expires_at: string;
}

export interface FamilyStatus {
  protection_session_id: string;
  status:
    | 'no_authorized_guardian'
    | 'family_sharing_disabled'
    | 'alert_pending'
    | 'alert_sent'
    | 'alert_delivered'
    | 'alert_acknowledged'
    | 'safety_check_requested'
    | 'elder_responded_safe'
    | 'elder_responded_need_help'
    | 'elder_responded_unsure'
    | 'standby';
  latest_alert_id: string | null;
  authorized_guardian_count: number;
  acknowledged_by_name: string | null;
  active_safety_check: SafetyCheck | null;
  contact_requested_by_name: string | null;
}
