import { describe, expect, it, vi } from 'vitest';
import { OutgoingAudioReplacementService } from './outgoingAudioService';

describe('OutgoingAudioReplacementService', () => {
  it('replaces outgoing sender track and restores previous muted state', async () => {
    const originalTrack = { enabled: false, stop: vi.fn() } as unknown as MediaStreamTrack;
    const syntheticTrack = { enabled: true, stop: vi.fn() } as unknown as MediaStreamTrack;
    const replaceTrack = vi.fn().mockResolvedValue(undefined);
    const sender = { track: originalTrack, replaceTrack } as unknown as RTCRtpSender;

    const fakeCtx = {
      state: 'running',
      resume: vi.fn().mockResolvedValue(undefined),
      close: vi.fn().mockResolvedValue(undefined),
      createMediaStreamDestination: () => ({
        stream: { getAudioTracks: () => [syntheticTrack] },
      }),
    };
    vi.stubGlobal('AudioContext', vi.fn(() => fakeCtx));

    const svc = new OutgoingAudioReplacementService();
    const rep = await svc.replaceOutgoingTrack(sender);
    expect(rep.ok).toBe(true);
    expect(svc.isTrackReplaced()).toBe(true);
    expect(replaceTrack).toHaveBeenCalledWith(syntheticTrack);
    expect(originalTrack.enabled).toBe(false);

    const rest = await svc.restoreOriginalTrack(sender);
    expect(rest.restored).toBe(true);
    expect(svc.isTrackReplaced()).toBe(false);
    expect(replaceTrack).toHaveBeenLastCalledWith(originalTrack);
    // Preserves previously muted state instead of unmuting automatically.
    expect(originalTrack.enabled).toBe(false);

    vi.unstubAllGlobals();
  });
});
