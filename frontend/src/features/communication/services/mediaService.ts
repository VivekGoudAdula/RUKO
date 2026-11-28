/**
 * RUKO Communication — Audio-only microphone capture & cleanup service.
 */

export async function acquireMicrophoneStream(): Promise<MediaStream> {
  if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
    throw new Error(
      'Microphone access is unavailable in this browser context. Use HTTPS or localhost.',
    );
  }

  try {
    return await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
      video: false,
    });
  } catch (err: unknown) {
    if (err instanceof DOMException) {
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        throw new Error(
          'Microphone permission was denied. Please allow microphone access to speak on the call.',
        );
      }
      if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        throw new Error('No microphone was found on this device.');
      }
      if (err.name === 'NotReadableError') {
        throw new Error('Microphone is currently in use by another application.');
      }
    }
    throw new Error('Could not access microphone for audio calling.');
  }
}

export function stopMediaStream(stream: MediaStream | null): void {
  if (!stream) return;
  stream.getTracks().forEach((track) => {
    track.stop();
  });
}

export function setStreamMuted(stream: MediaStream | null, muted: boolean): void {
  if (!stream) return;
  stream.getAudioTracks().forEach((track) => {
    track.enabled = !muted;
  });
}
