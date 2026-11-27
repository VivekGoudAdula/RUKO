import type { ReactElement } from 'react';
import { MicOff, Radio } from 'lucide-react';
import { cn } from '@/lib/cn';

export interface VoiceStatusDisplayProps {
  statusLabel: string;
  detail?: string;
  active?: boolean;
  unavailable?: boolean;
  className?: string;
}

/**
 * Presentation component for future voice pipeline status (Modules 04 & 06).
 * Displays a distinct unavailable state when no audio is being processed.
 */
export function VoiceStatusDisplay({
  statusLabel,
  detail,
  active = false,
  unavailable = false,
  className,
}: VoiceStatusDisplayProps): ReactElement {
  return (
    <div
      role="status"
      className={cn(
        'flex items-center justify-between gap-4 rounded-lg border p-4',
        unavailable
          ? 'border-border bg-surface-muted'
          : active
            ? 'border-primary-border bg-primary-soft'
            : 'border-border bg-surface',
        className,
      )}
    >
      <div className="flex items-center gap-3 min-w-0">
        {unavailable ? (
          <MicOff className="w-5 h-5 text-text-muted shrink-0" aria-hidden="true" />
        ) : (
          <Radio
            className={cn('w-5 h-5 shrink-0', active ? 'text-primary' : 'text-text-secondary')}
            aria-hidden="true"
          />
        )}
        <div className="min-w-0">
          <p className="text-base font-semibold text-text-primary truncate">{statusLabel}</p>
          {detail && <p className="text-sm text-text-secondary">{detail}</p>}
        </div>
      </div>

      {/* Static geometric waveform bars — no misleading animation when inactive */}
      <div aria-hidden="true" className="flex items-center gap-1 h-6 shrink-0">
        {[10, 18, 14, 22, 12].map((height, idx) => (
          <span
            key={idx}
            className={cn(
              'w-1 rounded-full',
              unavailable
                ? 'bg-border-strong'
                : active
                  ? 'bg-primary'
                  : 'bg-text-muted/40',
            )}
            style={{ height: unavailable ? '6px' : `${String(height)}px` }}
          />
        ))}
      </div>
    </div>
  );
}
