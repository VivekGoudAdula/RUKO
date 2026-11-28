import type { IceServerConfig, MediaConnectionState } from '../types/call';

export interface PeerConnectionCallbacks {
  onIceCandidate: (candidate: RTCIceCandidateInit) => void;
  onRemoteStream: (stream: MediaStream) => void;
  onStateChange: (state: MediaConnectionState) => void;
  onConnected: () => void;
}

/**
 * Wraps native RTCPeerConnection for audio-only WebRTC calls.
 * - Buffers ICE candidates received before remoteDescription is applied.
 * - Exposes the outgoing RTCRtpSender for future Module 08 track replacement.
 */
export class PeerConnectionService {
  private pc: RTCPeerConnection | null = null;
  private audioSender: RTCRtpSender | null = null;
  private pendingCandidates: RTCIceCandidateInit[] = [];
  private remoteDescriptionSet = false;
  private connectedNotified = false;

  init(iceServers: IceServerConfig[], localStream: MediaStream, cb: PeerConnectionCallbacks): void {
    this.close();

    const rtcServers: RTCIceServer[] = iceServers.map((s) => {
      const entry: RTCIceServer = { urls: s.urls };
      if (s.username) entry.username = s.username;
      if (s.credential) entry.credential = s.credential;
      return entry;
    });

    const pc = new RTCPeerConnection({ iceServers: rtcServers });
    this.pc = pc;
    this.remoteDescriptionSet = false;
    this.connectedNotified = false;
    this.pendingCandidates = [];

    localStream.getAudioTracks().forEach((track) => {
      const sender = pc.addTrack(track, localStream);
      this.audioSender = sender;
    });

    pc.onicecandidate = (event) => {
      if (event.candidate) {
        cb.onIceCandidate(event.candidate.toJSON());
      }
    };

    pc.ontrack = (event) => {
      const stream = event.streams[0] ?? new MediaStream([event.track]);
      cb.onRemoteStream(stream);
    };

    pc.onconnectionstatechange = () => {
      const state = pc.connectionState;
      if (state === 'connected') {
        cb.onStateChange('connected');
        if (!this.connectedNotified) {
          this.connectedNotified = true;
          cb.onConnected();
        }
      } else if (state === 'connecting' || state === 'new') {
        cb.onStateChange('connecting');
      } else if (state === 'disconnected') {
        cb.onStateChange('reconnecting');
      } else if (state === 'failed') {
        cb.onStateChange('failed');
      } else if (state === 'closed') {
        cb.onStateChange('closed');
      }
    };
  }

  async createOffer(): Promise<RTCSessionDescriptionInit> {
    if (!this.pc) throw new Error('Peer connection not initialized.');
    const offer = await this.pc.createOffer({ offerToReceiveAudio: true, offerToReceiveVideo: false });
    await this.pc.setLocalDescription(offer);
    return offer;
  }

  async acceptOfferAndCreateAnswer(
    offer: RTCSessionDescriptionInit,
  ): Promise<RTCSessionDescriptionInit> {
    if (!this.pc) throw new Error('Peer connection not initialized.');
    await this.pc.setRemoteDescription(new RTCSessionDescription(offer));
    this.remoteDescriptionSet = true;
    await this.flushCandidates();

    const answer = await this.pc.createAnswer();
    await this.pc.setLocalDescription(answer);
    return answer;
  }

  async applyAnswer(answer: RTCSessionDescriptionInit): Promise<void> {
    if (!this.pc) throw new Error('Peer connection not initialized.');
    await this.pc.setRemoteDescription(new RTCSessionDescription(answer));
    this.remoteDescriptionSet = true;
    await this.flushCandidates();
  }

  async addIceCandidate(candidate: RTCIceCandidateInit): Promise<void> {
    if (!this.pc) return;
    if (!this.remoteDescriptionSet) {
      this.pendingCandidates.push(candidate);
      return;
    }
    try {
      await this.pc.addIceCandidate(new RTCIceCandidate(candidate));
    } catch {
      // Ignore stale ICE candidates safely during teardown.
    }
  }

  getAudioSender(): RTCRtpSender | null {
    return this.audioSender;
  }

  close(): void {
    this.pendingCandidates = [];
    this.remoteDescriptionSet = false;
    this.connectedNotified = false;
    this.audioSender = null;
    if (this.pc) {
      this.pc.onicecandidate = null;
      this.pc.ontrack = null;
      this.pc.onconnectionstatechange = null;
      this.pc.close();
      this.pc = null;
    }
  }

  private async flushCandidates(): Promise<void> {
    if (!this.pc) return;
    const queued = this.pendingCandidates;
    this.pendingCandidates = [];
    for (const candidate of queued) {
      try {
        await this.pc.addIceCandidate(new RTCIceCandidate(candidate));
      } catch {
        // Ignore invalid/late candidates.
      }
    }
  }
}
