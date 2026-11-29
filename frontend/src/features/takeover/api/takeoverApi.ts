import { apiGet, apiPost } from '@/services/apiClient';
import type { TakeoverScope, TakeoverSessionSnapshot } from '../types/takeover';

export function fetchTakeoverState(callId: string) {
  return apiGet<TakeoverSessionSnapshot>(`/takeover/calls/${callId}`);
}

export function authorizeTakeover(callId: string, scope: TakeoverScope, locale: string) {
  return apiPost<TakeoverSessionSnapshot>(`/takeover/calls/${callId}/authorize`, {
    scope,
    locale,
  });
}

export function cancelTakeover(callId: string) {
  return apiPost<TakeoverSessionSnapshot | null>(`/takeover/calls/${callId}/cancel`);
}
