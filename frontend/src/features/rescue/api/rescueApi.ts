import { apiDelete, apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type { Incident, IncidentEvidenceItem } from '../types/rescue';

export function listIncidents() {
  return apiGet<Incident[]>('/incidents');
}

export function createIncidentForSession(
  protectionSessionId: string,
  sourceMode: 'webrtc' | 'speakerphone' | 'manual',
) {
  return apiPost<Incident>('/incidents', {
    protection_session_id: protectionSessionId,
    source_mode: sourceMode,
  });
}

export function getIncident(incidentId: string) {
  return apiGet<Incident>(`/incidents/${incidentId}`);
}

export function patchIncidentReport(incidentId: string, body: Record<string, unknown>) {
  return apiPatch<Incident>(`/incidents/${incidentId}`, body);
}

export function getIncidentEvidence(incidentId: string) {
  return apiGet<IncidentEvidenceItem[]>(`/incidents/${incidentId}/evidence`);
}

export function patchIncidentEvidence(
  incidentId: string,
  updates: Array<{ evidence_id: string; included?: boolean; redacted_content?: string }>,
) {
  return apiPatch<IncidentEvidenceItem[]>(`/incidents/${incidentId}/evidence`, { updates });
}

export function regenerateComplaint(incidentId: string) {
  return apiPost<Incident>(`/incidents/${incidentId}/generate`);
}

export function confirmIncidentReview(incidentId: string) {
  return apiPost<Incident>(`/incidents/${incidentId}/review`, { confirmed: true });
}

export function deleteIncident(incidentId: string) {
  return apiDelete<{ status: string; incident_id: string }>(`/incidents/${incidentId}`);
}
