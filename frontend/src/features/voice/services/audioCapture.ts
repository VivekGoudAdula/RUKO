/**
 * RUKO Voice — Browser AudioWorklet capture controller.
 * Disconnects only capture nodes on stop(); never stops caller-owned WebRTC tracks.
 */
export class AudioCaptureController {
  private context: AudioContext | null = null;
  private sourceNode: MediaStreamAudioSourceNode | null = null;
  private workletNode: AudioWorkletNode | null = null;

  async start(stream: MediaStream, onFrame: (pcmBuffer: ArrayBuffer) => void): Promise<void> {
    this.stop();

    const ctx = new AudioContext();
    this.context = ctx;
    if (ctx.state === 'suspended') {
      await ctx.resume();
    }

    await ctx.audioWorklet.addModule('/worklets/pcm-capture-processor.js');
    const sourceNode = ctx.createMediaStreamSource(stream);
    const workletNode = new AudioWorkletNode(ctx, 'ruko-pcm-capture', {
      numberOfInputs: 1,
      numberOfOutputs: 0,
    });

    workletNode.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
      onFrame(event.data);
    };

    sourceNode.connect(workletNode);
    this.sourceNode = sourceNode;
    this.workletNode = workletNode;
  }

  stop(): void {
    if (this.workletNode) {
      this.workletNode.port.onmessage = null;
      this.workletNode.disconnect();
      this.workletNode = null;
    }
    if (this.sourceNode) {
      this.sourceNode.disconnect();
      this.sourceNode = null;
    }
    if (this.context) {
      void this.context.close();
      this.context = null;
    }
  }
}
