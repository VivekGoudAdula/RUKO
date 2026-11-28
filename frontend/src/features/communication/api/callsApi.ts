import { apiGet, apiPost } from '@/services/apiClient';
import type { ApiResult } from '@/types/api';
import type { CallRecord, IceConfigResponse } from '../types/call';

export function fetchIceConfig(): Promise<ApiResult<IceConfigResponse>> {
  return apiGet<IceConfigResponse>('/calls/ice-config');
}

export function createCall(
  recipientUsername: string,
  callerPhoneNumber?: string,
): Promise<ApiResult<CallRecord>> {
  const payload: { recipient_username: string; caller_phone_number?: string } = {
    recipient_username: recipientUsername.trim(),
  };
  if (callerPhoneNumber && callerPhoneNumber.trim()) {
    payload.caller_phone_number = callerPhoneNumber.trim();
  }
  return apiPost<CallRecord>('/calls', payload);
}

export function getCall(callId: string): Promise<ApiResult<CallRecord>> {
  return apiGet<CallRecord>(`/calls/${callId}`);
}

export function listCalls(): Promise<ApiResult<{ calls: CallRecord[] }>> {
  return apiGet<{ calls: CallRecord[] }>('/calls');
}
