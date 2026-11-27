import type { ReactElement } from 'react';
import { Clock, Info } from 'lucide-react';
import { cn } from '@/lib/cn';
import type { CapabilityStatus } from '@/types/api';

export interface FeatureAvailabilityNoticeProps {
  featureName: string;
  status: Extract<CapabilityStatus, 'not_implemented' | 'unavailable' | 'not_configured'>;
  reason: string;
  className?: string;
}

/**
 * Explicitly communicates when a capability is not yet implemented,
 * unavailable, or awaiting configuration.
 */
export function FeatureAvailabilityNotice({
  featureName,
  status,
  reason,
  className,
}: FeatureAvailabilityNoticeProps): ReactElement {
  const isUnconfigured = status === 'not_configured';

  return (
    <div
      role="status"
      className={cn(
        'flex items-start gap-3 rounded-lg border p-4 text-sm',
        isUnconfigured
          ? 'border-warning/30 bg-warning-soft'
          : 'border-border bg-surface-muted',
        className,
      )}
    >
      {isUnconfigured ? (
        <Info className="w-5 h-5 text-warning shrink-0 mt-0.5" aria-hidden="true" />
      ) : (
        <Clock className="w-5 h-5 text-text-secondary shrink-0 mt-0.5" aria-hidden="true" />
      )}
      <div className="space-y-0.5">
        <p className="font-semibold text-text-primary">{featureName}</p>
        <p className="text-text-secondary leading-relaxed">{reason}</p>
      </div>
    </div>
  );
}
