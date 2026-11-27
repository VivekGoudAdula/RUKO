import type { ReactElement, ReactNode } from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { AlertCircle, AlertTriangle, CheckCircle2, Info } from 'lucide-react';
import { cn } from '@/lib/cn';

const alertVariants = cva(
  'flex items-start gap-3 rounded-lg border p-4 text-sm leading-relaxed',
  {
    variants: {
      variant: {
        info: 'bg-info-soft border-info/25 text-text-primary',
        success: 'bg-success-soft border-success/25 text-text-primary',
        warning: 'bg-warning-soft border-warning/30 text-text-primary',
        danger: 'bg-danger-soft border-danger/30 text-text-primary',
      },
    },
    defaultVariants: {
      variant: 'info',
    },
  },
);

const ICON_MAP = {
  info: <Info className="w-5 h-5 text-info shrink-0 mt-0.5" aria-hidden="true" />,
  success: <CheckCircle2 className="w-5 h-5 text-success shrink-0 mt-0.5" aria-hidden="true" />,
  warning: <AlertTriangle className="w-5 h-5 text-warning shrink-0 mt-0.5" aria-hidden="true" />,
  danger: <AlertCircle className="w-5 h-5 text-danger shrink-0 mt-0.5" aria-hidden="true" />,
} as const;

export interface AlertProps extends VariantProps<typeof alertVariants> {
  title?: string;
  children: ReactNode;
  role?: 'alert' | 'status';
  className?: string;
}

/**
 * Semantic alert banner. Always includes clear text alongside its icon.
 */
export function Alert({
  variant = 'info',
  title,
  children,
  role,
  className,
}: AlertProps): ReactElement {
  const resolvedVariant = variant ?? 'info';
  const resolvedRole = role ?? (resolvedVariant === 'danger' ? 'alert' : 'status');

  return (
    <div role={resolvedRole} className={cn(alertVariants({ variant }), className)}>
      {ICON_MAP[resolvedVariant]}
      <div className="space-y-1 min-w-0">
        {title && <p className="font-semibold text-text-primary">{title}</p>}
        <div className="text-text-secondary">{children}</div>
      </div>
    </div>
  );
}
