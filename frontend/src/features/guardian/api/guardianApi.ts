import { apiGet, apiPost } from '@/services/apiClient';
import type {
  FamilyStatus,
  GuardianAlert,
  SafetyCheck,
  TimelineEvent,
} from '../types/guardian';

export function fetchGuardianAlerts() {
  return apiGet<GuardianAlert[]>('/guardian/alerts');
}

export function fetchGuardianAlertDetail(alertId: string) {
  return apiGet<GuardianAlert>(`/guardian/alerts/${alertId}`);
}

export function acknowledgeAlert(alertId: string) {
  return apiPost<GuardianAlert>(`/guardian/alerts/${alertId}/acknowledge`);
}

export function fetchAlertTimeline(alertId: string) {
  return apiGet<TimelineEvent[]>(`/guardian/alerts/${alertId}/timeline`);
}

export function requestContactElder(alertId: string) {
  return apiPost<{ status: string; alert_id: string }>(`/guardian/alerts/${alertId}/contact`);
}

export function requestSafetyCheck(alertId: string) {
  return apiPost<SafetyCheck>(`/guardian/alerts/${alertId}/safety-check`);
}

export function fetchFamilyStatus(sessionId: string) {
  return apiGet<FamilyStatus>(`/sessions/${sessionId}/family-status`);
}

export function requestFamilySupport(sessionId: string, confirmOneTimeShare = false) {
  return apiPost<FamilyStatus>(`/sessions/${sessionId}/request-family-support`, {
    confirm_one_time_share: confirmOneTimeShare,
  });
}

export function respondToSafetyCheck(checkId: string, response: 'safe' | 'need_help' | 'unsure') {
  return apiPost<SafetyCheck>(`/safety-checks/${checkId}/respond`, { response });
}
