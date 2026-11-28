import type { WsEnvelope } from '../types/call';

type MessageHandler = (envelope: WsEnvelope) => void;
type StatusHandler = (connected: boolean) => void;

const PING_INTERVAL_MS = 25_000;
const BASE_RECONNECT_MS = 1_500;
const MAX_RECONNECT_MS = 15_000;

/**
 * Authenticated browser WebSocket client for /ws/communication.
 * Relies on the browser's HttpOnly ruko_session cookie (same-origin).
 */
export class CommunicationWebSocketClient {
  private ws: WebSocket | null = null;
  private pingTimer: number | null = null;
  private reconnectTimer: number | null = null;
  private reconnectAttempts = 0;
  private closedByCaller = false;
  private messageHandlers = new Set<MessageHandler>();
  private statusHandlers = new Set<StatusHandler>();

  connect(): void {
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return;
    }
    this.closedByCaller = false;
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = `${protocol}//${window.location.host}/ws/communication`;
    const socket = new WebSocket(url);
    this.ws = socket;

    socket.onopen = () => {
      this.reconnectAttempts = 0;
      this.notifyStatus(true);
      this.startHeartbeat();
    };

    socket.onmessage = (event) => {
      try {
        const parsed = JSON.parse(String(event.data)) as WsEnvelope;
        if (parsed.type === 'connection.pong') return;
        this.messageHandlers.forEach((handler) => {
          handler(parsed);
        });
      } catch {
        // Ignore malformed server frames safely.
      }
    };

    socket.onclose = (event) => {
      this.stopHeartbeat();
      this.ws = null;
      this.notifyStatus(false);
      // 4401 = unauthenticated / revoked session; do not spin-reconnect.
      if (!this.closedByCaller && event.code !== 4401) {
        this.scheduleReconnect();
      }
    };

    socket.onerror = () => {
      // onclose handles cleanup and reconnect.
    };
  }

  disconnect(): void {
    this.closedByCaller = true;
    this.stopHeartbeat();
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close(1000, 'Client disconnect');
      this.ws = null;
    }
    this.notifyStatus(false);
  }

  send(envelope: WsEnvelope): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return false;
    }
    this.ws.send(JSON.stringify(envelope));
    return true;
  }

  onMessage(handler: MessageHandler): () => void {
    this.messageHandlers.add(handler);
    return () => {
      this.messageHandlers.delete(handler);
    };
  }

  onStatusChange(handler: StatusHandler): () => void {
    this.statusHandlers.add(handler);
    return () => {
      this.statusHandlers.delete(handler);
    };
  }

  private startHeartbeat(): void {
    this.stopHeartbeat();
    this.pingTimer = window.setInterval(() => {
      this.send({ type: 'connection.ping', payload: {} });
    }, PING_INTERVAL_MS);
  }

  private stopHeartbeat(): void {
    if (this.pingTimer !== null) {
      window.clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer !== null) return;
    const delay = Math.min(BASE_RECONNECT_MS * 2 ** this.reconnectAttempts, MAX_RECONNECT_MS);
    this.reconnectAttempts += 1;
    this.reconnectTimer = window.setTimeout(() => {
      this.reconnectTimer = null;
      if (!this.closedByCaller) {
        this.connect();
      }
    }, delay);
  }

  private notifyStatus(connected: boolean): void {
    this.statusHandlers.forEach((handler) => {
      handler(connected);
    });
  }
}
