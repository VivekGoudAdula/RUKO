import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { VoiceStatusDisplay } from '@/components/safety/VoiceStatusDisplay';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import type { TranscriptSegment, VoicePipelineState } from '../types/voice';

export interface TranscriptPanelProps {
  state: VoicePipelineState;
  segments: TranscriptSegment[];
  backpressureCount?: number;
}

function formatMs(ms: number): string {
  const totalSec = Math.floor(ms / 1000);
  const mins = Math.floor(totalSec / 60);
  const secs = totalSec % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * Displays live voice pipeline status and rolling finalized transcript segments.
 */
export function TranscriptPanel({
  state,
  segments,
  backpressureCount = 0,
}: TranscriptPanelProps): ReactElement {
  const { t } = useTranslation('voice');
  const isActive = state === 'listening' || state === 'speech_detected' || state === 'transcribing';
  const isUnavailable = state === 'unavailable' || state === 'error';

  return (
    <div className="space-y-4">
      <VoiceStatusDisplay
        statusLabel={t(`states.${state}`)}
        detail={
          backpressureCount > 0
            ? t('transcript.backpressureDetail', { count: backpressureCount })
            : t('transcript.rollingNotice')
        }
        active={isActive}
        unavailable={isUnavailable}
      />

      <Card>
        <CardHeader>
          <h2 className="font-display text-lg font-semibold leading-snug text-text-primary">
            {t('transcript.title')}
          </h2>
          <CardDescription>{t('transcript.subtitle')}</CardDescription>
        </CardHeader>
        <CardContent>
          {segments.length === 0 ? (
            <p className="text-sm text-text-secondary">{t('transcript.empty')}</p>
          ) : (
            <ul className="space-y-3" aria-live="polite">
              {segments.map((seg) => (
                <li
                  key={seg.segment_id}
                  className="rounded-lg border border-border bg-surface-muted p-3 space-y-1.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant={seg.speaker === 'caller' ? 'warning' : 'neutral'}>
                        {t(`speakers.${seg.speaker}`, { defaultValue: seg.speaker })}
                      </Badge>
                      {seg.language && <Badge variant="primary">{seg.language.toUpperCase()}</Badge>}
                      <Badge variant={seg.quality === 'usable' ? 'success' : 'warning'}>
                        {t(`quality.${seg.quality}`, { defaultValue: seg.quality })}
                      </Badge>
                    </div>
                    <span className="font-mono text-text-muted">
                      {formatMs(seg.start_ms)} · {seg.processing_latency_ms} ms
                    </span>
                  </div>
                  <p className="text-base text-text-primary leading-relaxed">{seg.text}</p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
