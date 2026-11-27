import type { ReactElement } from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { cn } from '@/lib/cn';
import { Button } from '@/components/ui/Button';

export interface ErrorStateProps {
  title: string;
  description: string;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}

/**
 * Reusable accessible error state with optional retry action.
 */
export function ErrorState({
  title,
  description,
  onRetry,
  retryLabel = 'Try again',
  className,
}: ErrorStateProps): ReactElement {
  return (
    <div
      role="alert"
      className={cn(
        'rounded-lg border border-danger/30 bg-danger-soft p-6 space-y-3',
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-danger shrink-0 mt-0.5" aria-hidden="true" />
        <div className="space-y-1">
          <h3 className="font-display text-base font-semibold text-danger-strong">
            {title}
          </h3>
          <p className="text-sm text-text-secondary leading-relaxed">{description}</p>
        </div>
      </div>

      {onRetry && (
        <div>
          <Button
            variant="outline"
            size="sm"
            onClick={onRetry}
            leftIcon={<RefreshCw className="w-4 h-4" />}
          >
            {retryLabel}
          </Button>
        </div>
      )}
    </div>
  );
}
