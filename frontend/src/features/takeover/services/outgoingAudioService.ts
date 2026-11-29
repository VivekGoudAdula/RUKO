/**
 * Replaces the outgoing WebRTC RTCRtpSender audio track with a synthetic
 * AudioContext -> MediaStreamAudioDestinationNode track for Ruko Takeover,
 * preserving and restoring the original microphone track and mute state.
 */
export class OutgoingAudioReplacementService {
  private audioCtx: AudioContext | null = null;
  private destination: MediaStreamAudioDestinationNode | null = null;
  private syntheticTrack: MediaStreamTrack | null = null;
  private originalTrack: MediaStreamTrack | null = null;
  private previousMicEnabled = true;
  private activeSource: AudioBufferSourceNode | null = null;
  private replaced = false;

  isTrackReplaced(): boolean {
    return this.replaced;
  }

  async replaceOutgoingTrack(sender: RTCRtpSender | null): Promise<{ ok: boolean; error?: string }> {
    if (!sender) {
      return { ok: false, error: 'WebRTC audio sender is unavailable.' };
    }
    const orig = sender.track;
    if (!orig) {
      return { ok: false, error: 'Original microphone track is missing.' };
    }

    try {
      const win = window as unknown as {
        AudioContext?: typeof AudioContext;
        webkitAudioContext?: typeof AudioContext;
      };
      const Ctx = win.AudioContext ?? win.webkitAudioContext;
      if (!Ctx) {
        return { ok: false, error: 'Web Audio API is unavailable.' };
      }

      const ctx = new Ctx();
      if (ctx.state === 'suspended') {
        await ctx.resume();
      }
      const dest = ctx.createMediaStreamDestination();
      const synTrack = dest.stream.getAudioTracks()[0] ?? null;
      if (!synTrack) {
        await ctx.close();
        return { ok: false, error: 'Failed to create synthetic MediaStreamTrack.' };
      }

      this.previousMicEnabled = orig.enabled;
      orig.enabled = false;
      await sender.replaceTrack(synTrack);

      this.audioCtx = ctx;
      this.destination = dest;
      this.syntheticTrack = synTrack;
      this.originalTrack = orig;
      this.replaced = true;
      return { ok: true };
    } catch (err: unknown) {
      orig.enabled = this.previousMicEnabled;
      await this.cleanupNodes();
      return {
        ok: false,
        error: err instanceof Error ? err.message : 'Track replacement failed.',
      };
    }
  }

  async playResponseUrl(
    audioUrl: string,
    options: {
      monitorLocally?: boolean;
      onStart: () => void;
      onEnd: () => void;
      onError: (reason: string) => void;
    },
  ): Promise<void> {
    if (!this.audioCtx || !this.destination || !this.replaced) {
      options.onError('synthetic_track_not_active');
      return;
    }

    this.stopCurrentResponse();

    try {
      const resp = await fetch(audioUrl);
      if (!resp.ok) {
        options.onError(`http_${String(resp.status)}`);
        return;
      }
      const arrBuf = await resp.arrayBuffer();
      const decoded = await this.audioCtx.decodeAudioData(arrBuf);
      const source = this.audioCtx.createBufferSource();
      source.buffer = decoded;
      source.connect(this.destination);

      if (options.monitorLocally) {
        const localGain = this.audioCtx.createGain();
        localGain.gain.value = 0.4;
        source.connect(localGain);
        localGain.connect(this.audioCtx.destination);
      }

      this.activeSource = source;
      source.onended = () => {
        if (this.activeSource === source) {
          this.activeSource = null;
          options.onEnd();
        }
      };

      options.onStart();
      source.start(0);
    } catch (err: unknown) {
      options.onError(err instanceof Error ? err.message : 'audio_decode_failed');
    }
  }

  stopCurrentResponse(): void {
    if (this.activeSource) {
      try {
        this.activeSource.onended = null;
        this.activeSource.stop();
        this.activeSource.disconnect();
      } catch {
        // Ignore already-stopped source nodes.
      }
      this.activeSource = null;
    }
  }

  async restoreOriginalTrack(sender: RTCRtpSender | null): Promise<{ restored: boolean; error?: string }> {
    this.stopCurrentResponse();
    const orig = this.originalTrack;
    const prevEnabled = this.previousMicEnabled;
    this.replaced = false;

    if (!orig) {
      await this.cleanupNodes();
      return { restored: false, error: 'Original microphone track reference missing.' };
    }

    try {
      if (sender) {
        await sender.replaceTrack(orig);
      }
      // Preserve prior mute state: never unmute a previously muted microphone.
      orig.enabled = prevEnabled;
      await this.cleanupNodes();
      return { restored: true };
    } catch (err: unknown) {
      orig.enabled = false;
      await this.cleanupNodes();
      return {
        restored: false,
        error: err instanceof Error ? err.message : 'Microphone restoration failed.',
      };
    }
  }

  private async cleanupNodes(): Promise<void> {
    if (this.syntheticTrack) {
      this.syntheticTrack.stop();
      this.syntheticTrack = null;
    }
    this.destination = null;
    this.originalTrack = null;
    if (this.audioCtx) {
      try {
        await this.audioCtx.close();
      } catch {
        // Ignore close errors.
      }
      this.audioCtx = null;
    }
  }
}
