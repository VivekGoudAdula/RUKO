import type { ReactElement } from 'react';
import {
  AlertTriangle,
  HelpCircle,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
} from 'lucide-react';
import { cn } from '@/lib/cn';

export type RiskLevel =
  | 'low_detected'
  | 'elevated'
  | 'high'
  | 'uncertain'
  | 'unavailable';

export interface RiskIndicatorProps {
  level: RiskLevel;
  label: string;
  explanation?: string;
  className?: string;
}

const RISK_STYLES: Record<
  RiskLevel,
  { container: string; icon: ReactElement; textColor: string }
> = {
  low_detected: {
    container: 'bg-success-soft border-success/25',
    icon: <ShieldCheck className="w-5 h-5 text-success shrink-0" aria-hidden="true" />,
    textColor: 'text-success',
  },
  elevated: {
    container: 'bg-warning-soft border-warning/30',
    icon: <AlertTriangle className="w-5 h-5 text-warning shrink-0" aria-hidden="true" />,
    textColor: 'text-warning',
  },
  high: {
    container: 'bg-danger-soft border-danger/35',
    icon: <ShieldAlert className="w-5 h-5 text-danger shrink-0" aria-hidden="true" />,
    textColor: 'text-danger-strong',
  },
  uncertain: {
    container: 'bg-info-soft border-info/25',
    icon: <HelpCircle className="w-5 h-5 text-info shrink-0" aria-hidden="true" />,
    textColor: 'text-info',
  },
  unavailable: {
    container: 'bg-surface-muted border-border',
    icon: <ShieldOff className="w-5 h-5 text-text-secondary shrink-0" aria-hidden="true" />,
    textColor: 'text-text-secondary',
  },
};

/**
 * Presentation-only risk assessment indicator.
 * Note: Low detected risk never implies a verified safe caller.
 */
export function RiskIndicator({
  level,
  label,
  explanation,
  className,
}: RiskIndicatorProps): ReactElement {
  const style = RISK_STYLES[level];

  return (
    <div
      role="status"
      className={cn('rounded-lg border p-4 space-y-1', style.container, className)}
    >
      <div className="flex items-center gap-2.5">
        {style.icon}
        <span className={cn('text-base font-semibold', style.textColor)}>{label}</span>
      </div>
      {explanation && (
        <p className="text-sm text-text-secondary pl-7 leading-relaxed">{explanation}</p>
      )}
    </div>
  );
}
