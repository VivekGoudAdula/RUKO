import { useEffect, useRef, useState } from 'react';
import type { GuardianAlert, SafetyCheck } from '../types/guardian';

export interface UseGuardianSocketOptions {
  enabled: boolean;
  onAlertReceived?: (alert: GuardianAlert) => void;
  onAlertCancelled?: (alertId: string) => void;
  onSafetyCheckResponded?: (check: SafetyCheck) => void;
}

/**
 * Connects to authenticated /ws/guardian, sends validated delivery receipts
 * upon receiving alerts, and auto-reconnects on transient drops.
 */
export function useGuardianSocket({
  enabled,
  onAlertReceived,
  onAlertCancelled,
  onSafetyCheckResponded,
}: UseGuardianSocketOptions) {
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const callbacksRef = useRef({ onAlertReceived, onAlertCancelled, onSafetyCheckResponded });
  callbacksRef.current = { onAlertReceived, onAlertCancelled, onSafetyCheckResponded };

  useEffect(() => {
    if (!enabled) {
      setConnected(false);
      return;
    }

    let disposed = false;
    let retryTimer: number | null = null;

    const connect = () => {
      if (disposed) return;
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const socket = new WebSocket(`${protocol}//${window.location.host}/ws/guardian`);
      wsRef.current = socket;

      socket.onopen = () => {
        if (!disposed) {
          setConnected(true);
        }
      };

      socket.onmessage = (event) => {
        try {
          const msg = JSON.parse(String(event.data)) as {
            type: string;
            payload: Record<string, unknown>;
          };
          if (msg.type === 'guardian.alert.created') {
            const alert = msg.payload as unknown as GuardianAlert;
            if (socket.readyState === WebSocket.OPEN && alert.alert_id) {
              socket.send(
                JSON.stringify({ type: 'guardian.alert.received', alert_id: alert.alert_id }),
              );
            }
            callbacksRef.current.onAlertReceived?.(alert);
          } else if (msg.type === 'guardian.alert.cancelled') {
            const id = typeof msg.payload.alert_id === 'string' ? msg.payload.alert_id : '';
            if (id) {
              callbacksRef.current.onAlertCancelled?.(id);
            }
          } else if (msg.type === 'guardian.safety_check.responded') {
            callbacksRef.current.onSafetyCheckResponded?.(msg.payload as unknown as SafetyCheck);
          }
        } catch {
          // Ignore malformed JSON frames.
        }
      };

      socket.onclose = () => {
        setConnected(false);
        wsRef.current = null;
        if (!disposed) {
          retryTimer = window.setTimeout(connect, 3000);
        }
      };
    };

    connect();
    return () => {
      disposed = true;
      if (retryTimer !== null) {
        window.clearTimeout(retryTimer);
      }
      wsRef.current?.close();
      wsRef.current = null;
      setConnected(false);
    };
  }, [enabled]);

  return { connected };
}
