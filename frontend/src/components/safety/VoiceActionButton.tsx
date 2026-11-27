import type { ReactElement } from 'react';
import { AlertTriangle, Loader2, Mic, MicOff, Volume2 } from 'lucide-react';
import { cn } from '@/lib/cn';

export type VoiceActionState =
  | 'idle'
  | 'listening'
  | 'processing'
  | 'warning'
  | 'unavailable';

export interface VoiceActionButtonProps {
  label: string;
  description?: string;
  state?: VoiceActionState;
  disabled?: boolean;
  loading?: boolean;
  onActivate?: () => void;
  className?: string;
}

const STATE_STYLES: Record<VoiceActionState, { ring: string; icon: ReactElement }> = {
  idle: {
    ring: 'bg-primary text-text-inverse hover:bg-primary-hover',
    icon: <Mic className="w-7 h-7" aria-hidden="true" />,
  },
  listening: {
    ring: 'bg-primary-strong text-text-inverse ring-4 ring-primary-border',
    icon: <Volume2 className="w-7 h-7" aria-hidden="true" />,
  },
  processing: {
    ring: 'bg-info text-text-inverse',
    icon: <Loader2 className="w-7 h-7 ruko-spinner" aria-hidden="true" />,
  },
  warning: {
    ring: 'bg-danger text-text-inverse hover:bg-danger-strong',
    icon: <AlertTriangle className="w-7 h-7" aria-hidden="true" />,
  },
  unavailable: {
    ring: 'bg-surface-muted text-text-muted border border-border-strong',
    icon: <MicOff className="w-7 h-7" aria-hidden="true" />,
  },
};

/**
 * Large microphone-oriented presentation component for future voice workflows.
 * Module 01: Does NOT request microphone permission.
 */
export function VoiceActionButton({
  label,
  description,
  state = 'idle',
  disabled = false,
  loading = false,
  onActivate,
  className,
}: VoiceActionButtonProps): ReactElement {
  const effectiveState: VoiceActionState = loading ? 'processing' : state;
  const style = STATE_STYLES[effectiveState];
  const isDisabled = disabled || effectiveState === 'unavailable' || loading;

  return (
    <div className={cn('inline-flex flex-col items-center text-center gap-3', className)}>
      <button
        type="button"
        disabled={isDisabled}
        aria-label={label}
        aria-busy={loading || undefined}
        onClick={onActivate}
        className={cn(
          'w-20 h-20 rounded-full inline-flex items-center justify-center transition-colors cursor-pointer',
          'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-4',
          'disabled:opacity-60 disabled:cursor-not-allowed',
          style.ring,
        )}
      >
        {style.icon}
      </button>
      <div className="space-y-0.5 max-w-xs">
        <p className="text-base font-semibold text-text-primary">{label}</p>
        {description && (
          <p className="text-sm text-text-secondary leading-snug">{description}</p>
        )}
      </div>
    </div>
  );
}
