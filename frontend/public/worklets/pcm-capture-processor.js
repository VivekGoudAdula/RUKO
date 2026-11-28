/**
 * RUKO AudioWorkletProcessor — Mono 16 kHz PCM16 capture with stateful resampling
 * and anti-aliasing low-pass filtering.
 */
class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.targetRate = 16000;
    this.frameSamples = 1600; // 100 ms at 16 kHz = 3,200 PCM16 bytes
    this.frameBuffer = new Int16Array(this.frameSamples);
    this.frameOffset = 0;
    this.phase = 0;
    this.prevFiltered = 0;
    this.lastInputSample = 0;
    this.hasLastInput = false;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || input.length === 0 || !input[0] || input[0].length === 0) {
      return true;
    }

    const numChannels = input.length;
    const blockLen = input[0].length;
    const inputRate = sampleRate; // Global AudioWorkletGlobalScope.sampleRate
    const ratio = inputRate / this.targetRate;

    // Simple 1-pole low-pass filter before downsampling to reduce aliasing.
    const cutoffRatio = Math.min(0.45, (this.targetRate * 0.45) / inputRate);
    const alpha = inputRate > this.targetRate ? Math.min(1, 2 * Math.PI * cutoffRatio) : 1;

    // Mix to mono and apply anti-aliasing filter.
    const mono = new Float32Array(blockLen);
    for (let i = 0; i < blockLen; i++) {
      let sum = 0;
      for (let ch = 0; ch < numChannels; ch++) {
        sum += input[ch][i] || 0;
      }
      const avg = sum / numChannels;
      this.prevFiltered = this.prevFiltered + alpha * (avg - this.prevFiltered);
      mono[i] = this.prevFiltered;
    }

    // Stateful linear resampling across blocks.
    let pos = this.phase;
    while (pos < blockLen) {
      const idx0 = Math.floor(pos);
      const frac = pos - idx0;
      const s0 = idx0 < 0 && this.hasLastInput ? this.lastInputSample : mono[Math.max(0, idx0)];
      const s1 = idx0 + 1 < blockLen ? mono[idx0 + 1] : s0;
      const sample = s0 + (s1 - s0) * frac;

      const clamped = Math.max(-1, Math.min(1, sample));
      this.frameBuffer[this.frameOffset++] =
        clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);

      if (this.frameOffset >= this.frameSamples) {
        const out = this.frameBuffer.slice(0);
        this.port.postMessage(out.buffer, [out.buffer]);
        this.frameOffset = 0;
      }
      pos += ratio;
    }

    this.phase = pos - blockLen;
    this.lastInputSample = mono[blockLen - 1];
    this.hasLastInput = true;
    return true;
  }
}

registerProcessor('ruko-pcm-capture', PcmCaptureProcessor);
