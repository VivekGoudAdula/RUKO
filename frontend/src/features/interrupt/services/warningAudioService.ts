const SILENT_WAV_DATA_URI =
  'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA';

let sharedUnlockedAudio: HTMLAudioElement | null = null;
let sharedAudioUnlocked = false;

/**
 * Unlock browser audio playback from a user gesture (e.g. answering a protected call).
 * Primes both AudioContext and a reusable HTMLAudioElement so subsequent WebSocket-triggered
 * spoken warnings play without NotAllowedError.
 */
export async function unlockWarningAudio(): Promise<boolean> {
  sharedAudioUnlocked = true;
  let ok = false;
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
    ok = true;
  } catch {
    ok = false;
  }

  try {
    if (!sharedUnlockedAudio) {
      sharedUnlockedAudio = new Audio();
    }
    sharedUnlockedAudio.src = SILENT_WAV_DATA_URI;
    sharedUnlockedAudio.volume = 0;
    await sharedUnlockedAudio.play();
    sharedUnlockedAudio.pause();
    sharedUnlockedAudio.currentTime = 0;
    ok = true;
  } catch {
    // Ignore if silent prime is blocked; playUrl will still attempt playback/fallback.
  }

  return ok;
}

/**
 * Primary bundled audio playback service for localized RUKO spoken warnings.
 * Plays local static MP3 assets without any external runtime API dependency.
 */
export class WarningAudioService {
  private audio: HTMLAudioElement | null = null;
  private unlocked = sharedAudioUnlocked;

  async unlockAudio(): Promise<boolean> {
    const res = await unlockWarningAudio();
    this.unlocked = sharedAudioUnlocked;
    return res;
  }

  isUnlocked(): boolean {
    return this.unlocked || sharedAudioUnlocked;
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
    const el = sharedUnlockedAudio ?? new Audio();
    sharedUnlockedAudio = el;
    el.src = url;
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
