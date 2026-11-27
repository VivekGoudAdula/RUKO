import type { ReactElement, ReactNode } from 'react';
import { ShieldAlert } from 'lucide-react';
import { cn } from '@/lib/cn';

export interface SafetyInstructionCardProps {
  title: string;
  instruction: string;
  action?: ReactNode;
  severity?: 'standard' | 'urgent';
  className?: string;
}

/**
 * Prominent instruction card for elder-friendly safety guidance.
 */
export function SafetyInstructionCard({
  title,
  instruction,
  action,
  severity = 'standard',
  className,
}: SafetyInstructionCardProps): ReactElement {
  const isUrgent = severity === 'urgent';

  return (
    <section
      aria-label={title}
      className={cn(
        'rounded-xl border-2 p-6 space-y-4',
        isUrgent
          ? 'border-danger bg-danger-soft'
          : 'border-primary-border bg-primary-soft',
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <ShieldAlert
          aria-hidden="true"
          className={cn(
            'w-7 h-7 shrink-0 mt-0.5',
            isUrgent ? 'text-danger' : 'text-primary',
          )}
        />
        <div className="space-y-1.5">
          <h3 className="font-display text-xl font-bold text-text-primary">{title}</h3>
          <p className="text-lg text-text-primary leading-relaxed">{instruction}</p>
        </div>
      </div>

      {action && <div>{action}</div>}
    </section>
  );
}
