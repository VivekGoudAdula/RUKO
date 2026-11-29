import type { RiskAssessment, SenseStatus } from '@/features/sense/types/sense';
import type { AudioSourceType, SpeechLanguage, TranscriptSegment } from '../types/voice';

export interface AudioSocketCallbacks {
  onReady: (info: { model_status: string; vad_mode: string }) => void;
  onStatus: (state: 'listening' | 'speech_detected' | 'transcribing', vadMode: string) => void;
  onTranscript: (segment: TranscriptSegment) => void;
  onRiskAssessment?: (assessment: RiskAssessment) => void;
  onSenseStatus?: (status: SenseStatus) => void;
  onInterventionEvent?: (type: string, payload: Record<string, unknown>) => void;
  onGuardianEvent?: (type: string, payload: Record<string, unknown>) => void;
  onTakeoverEvent?: (type: string, payload: Record<string, unknown>) => void;
  onBackpressure: () => void;
  onError: (message: string) => void;
  onClose: () => void;
}

/**
 * Authenticated WebSocket client for /ws/audio/{protection_session_id}.
 * Sends validated JSON start/control events and binary 16kHz PCM16 frames.
 */
export class AudioStreamSocket {
  private ws: WebSocket | null = null;
  private ready = false;

  connect(
    protectionSessionId: string,
    params: { source: AudioSourceType; callId: string | null; language: SpeechLanguage },
    cb: AudioSocketCallbacks,
  ): void {
    this.disconnect();

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = `${protocol}//${window.location.host}/ws/audio/${protectionSessionId}`;
    const socket = new WebSocket(url);
    socket.binaryType = 'arraybuffer';
    this.ws = socket;
    this.ready = false;

    socket.onopen = () => {
      socket.send(
        JSON.stringify({
          type: 'audio.start',
          source: params.source,
          call_id: params.callId,
          sample_rate: 16000,
          channels: 1,
          encoding: 'pcm_s16le',
          language: params.language,
        }),
      );
    };

    socket.onmessage = (event) => {
      try {
        const msg = JSON.parse(String(event.data)) as { type: string; payload: Record<string, unknown> };
        if (msg.type === 'audio.ready') {
          this.ready = true;
          const modelStatus =
            typeof msg.payload.model_status === 'string' ? msg.payload.model_status : 'initializing';
          const vadMode = typeof msg.payload.vad_mode === 'string' ? msg.payload.vad_mode : 'silero';
          cb.onReady({ model_status: modelStatus, vad_mode: vadMode });
        } else if (msg.type === 'voice.status') {
          const vadMode = typeof msg.payload.vad_mode === 'string' ? msg.payload.vad_mode : 'silero';
          cb.onStatus(
            msg.payload.state as 'listening' | 'speech_detected' | 'transcribing',
            vadMode,
          );
        } else if (msg.type === 'transcript.segment') {
          cb.onTranscript(msg.payload as unknown as TranscriptSegment);
        } else if (msg.type === 'risk.updated' || msg.type === 'risk.escalated') {
          cb.onRiskAssessment?.(msg.payload as unknown as RiskAssessment);
        } else if (msg.type === 'sense.status') {
          cb.onSenseStatus?.(msg.payload as unknown as SenseStatus);
        } else if (msg.type.startsWith('intervention.')) {
          cb.onInterventionEvent?.(msg.type, msg.payload);
        } else if (msg.type.startsWith('guardian.')) {
          cb.onGuardianEvent?.(msg.type, msg.payload);
        } else if (msg.type.startsWith('takeover.')) {
          cb.onTakeoverEvent?.(msg.type, msg.payload);
        } else if (msg.type === 'audio.backpressure') {
          cb.onBackpressure();
        } else if (msg.type === 'audio.error') {
          const errMsg =
            typeof msg.payload.message === 'string' ? msg.payload.message : 'Audio stream error.';
          cb.onError(errMsg);
        }
      } catch {
        // Ignore malformed JSON frames.
      }
    };

    socket.onclose = () => {
      this.ready = false;
      this.ws = null;
      cb.onClose();
    };
  }

  sendPcmFrame(buffer: ArrayBuffer): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN && this.ready) {
      this.ws.send(buffer);
    }
  }

  setLanguage(language: SpeechLanguage): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: 'audio.language', language }));
    }
  }

  sendJson(payload: Record<string, unknown>): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(payload));
    }
  }

  disconnect(): void {
    this.ready = false;
    if (this.ws) {
      if (this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ type: 'audio.stop', reason: 'user_stop' }));
      }
      this.ws.close(1000, 'Monitoring stopped');
      this.ws = null;
    }
  }
}
