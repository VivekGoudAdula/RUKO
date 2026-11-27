import type { ReactElement, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export interface EmptyStateProps {
  icon: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
  className?: string;
}

/**
 * Reusable empty-state presentation.
 */
export function EmptyState({
  icon,
  title,
  description,
  action,
  className,
}: EmptyStateProps): ReactElement {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center text-center rounded-lg border border-border bg-surface p-8 space-y-3',
        className,
      )}
    >
      <div
        aria-hidden="true"
        className="w-12 h-12 rounded-full bg-surface-muted text-text-secondary flex items-center justify-center"
      >
        {icon}
      </div>
      <h3 className="font-display text-lg font-semibold text-text-primary">{title}</h3>
      <p className="text-sm text-text-secondary max-w-md leading-relaxed">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}
