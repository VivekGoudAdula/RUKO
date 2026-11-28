/**
 * Secondary Web Speech API (speechSynthesis) fallback for predefined safety warnings.
 * Never sends private transcripts; reports unavailability honestly when unsupported.
 */
export class SpeechSynthesisFallbackService {
  private voices: SpeechSynthesisVoice[] = [];
  private listenerAttached = false;

  constructor() {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      this.voices = window.speechSynthesis.getVoices();
      if (!this.listenerAttached) {
        this.listenerAttached = true;
        window.speechSynthesis.addEventListener('voiceschanged', () => {
          this.voices = window.speechSynthesis.getVoices();
        });
      }
    }
  }

  isSupported(): boolean {
    return typeof window !== 'undefined' && 'speechSynthesis' in window;
  }

  private findVoice(locale: string): SpeechSynthesisVoice | null {
    if (this.voices.length === 0 && this.isSupported()) {
      this.voices = window.speechSynthesis.getVoices();
    }
    const exact = this.voices.filter((v) => v.lang.toLowerCase() === locale.toLowerCase());
    const exactLocal = exact.find((v) => v.localService);
    if (exactLocal) return exactLocal;
    if (exact[0]) return exact[0];

    const prefix = (locale.split('-')[0] ?? 'en').toLowerCase();
    const partial = this.voices.filter((v) => v.lang.toLowerCase().startsWith(prefix));
    return partial.find((v) => v.localService) ?? partial[0] ?? null;
  }

  speak(
    text: string,
    locale: string,
    options: {
      volume: number;
      rate?: number;
      onStart: () => void;
      onEnd: () => void;
      onError: (reason: string) => void;
    },
  ): boolean {
    if (!this.isSupported()) {
      options.onError('speech_synthesis_unsupported');
      return false;
    }

    const voice = this.findVoice(locale);
    if (!voice && !locale.startsWith('en')) {
      // Do not pretend a Telugu/Tamil/Bengali voice exists if browser lacks one.
      options.onError('voice_locale_unavailable');
      return false;
    }

    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    if (voice) {
      utter.voice = voice;
    }
    utter.volume = Math.max(0, Math.min(1, options.volume));
    utter.rate = options.rate ?? 0.92;
    utter.onstart = () => {
      options.onStart();
    };
    utter.onend = () => {
      options.onEnd();
    };
    utter.onerror = () => {
      options.onError('speech_synthesis_error');
    };

    window.speechSynthesis.speak(utter);
    return true;
  }

  stop(): void {
    if (this.isSupported()) {
      window.speechSynthesis.cancel();
    }
  }
}
