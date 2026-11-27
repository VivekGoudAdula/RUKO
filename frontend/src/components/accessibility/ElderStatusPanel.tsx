import type { ReactElement, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export interface ElderStatusPanelProps {
  heading: string;
  explanation: string;
  icon: ReactNode;
  tone?: 'neutral' | 'safe' | 'caution';
  action?: ReactNode;
  className?: string;
}

/**
 * Calm, plain-language status panel for elder-facing screens.
 */
export function ElderStatusPanel({
  heading,
  explanation,
  icon,
  tone = 'neutral',
  action,
  className,
}: ElderStatusPanelProps): ReactElement {
  const toneClasses =
    tone === 'safe'
      ? 'border-primary-border bg-primary-soft'
      : tone === 'caution'
        ? 'border-warning/35 bg-warning-soft'
        : 'border-border bg-surface';

  return (
    <section
      aria-label={heading}
      className={cn('rounded-xl border-2 p-6 space-y-4', toneClasses, className)}
    >
      <div className="flex items-start gap-4">
        <div
          aria-hidden="true"
          className="w-12 h-12 rounded-xl bg-surface flex items-center justify-center shrink-0 border border-border"
        >
          {icon}
        </div>
        <div className="space-y-1.5">
          <h2 className="font-display text-2xl font-bold text-text-primary leading-snug">
            {heading}
          </h2>
          <p className="text-lg text-text-secondary leading-relaxed">{explanation}</p>
        </div>
      </div>
      {action && <div>{action}</div>}
    </section>
  );
}
