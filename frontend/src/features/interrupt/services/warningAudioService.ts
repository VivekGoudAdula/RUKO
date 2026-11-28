/**
 * Primary bundled audio playback service for localized RUKO spoken warnings.
 * Plays local static MP3 assets without any external runtime API dependency.
 */
export class WarningAudioService {
  private audio: HTMLAudioElement | null = null;
  private unlocked = false;

  async unlockAudio(): Promise<boolean> {
    this.unlocked = true;
    try {
      const win = window as unknown as {
        AudioContext?: typeof AudioContext;
        webkitAudioContext?: typeof AudioContext;
      };
      const Ctx = win.AudioContext ?? win.webkitAudioContext;
      if (Ctx) {
        const ctx = new Ctx();
        if (ctx.state === 'suspended') {
          await ctx.resume();
        }
        await ctx.close();
      }
      return true;
    } catch {
      return false;
    }
  }

  isUnlocked(): boolean {
    return this.unlocked;
  }

  playUrl(
    url: string,
    options: {
      volume: number;
      onStart: () => void;
      onEnd: () => void;
      onError: (reason: string, blocked: boolean) => void;
    },
  ): void {
    this.stop();
    const el = new Audio(url);
    el.volume = Math.max(0, Math.min(1, options.volume));
    this.audio = el;

    el.onended = () => {
      if (this.audio === el) {
        this.audio = null;
        options.onEnd();
      }
    };
    el.onerror = () => {
      if (this.audio === el) {
        this.audio = null;
        options.onError('audio_decode_or_load_error', false);
      }
    };

    void el
      .play()
      .then(() => {
        this.unlocked = true;
        options.onStart();
      })
      .catch((err: unknown) => {
        if (this.audio === el) {
          this.audio = null;
        }
        const name = err instanceof Error ? err.name : '';
        const blocked = name === 'NotAllowedError';
        options.onError(blocked ? 'autoplay_blocked' : 'playback_failed', blocked);
      });
  }

  stop(): void {
    if (this.audio) {
      this.audio.pause();
      this.audio.currentTime = 0;
      this.audio = null;
    }
  }
}
