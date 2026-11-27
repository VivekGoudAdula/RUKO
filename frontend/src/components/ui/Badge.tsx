import type { HTMLAttributes, ReactElement, ReactNode } from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/cn';

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold leading-none whitespace-nowrap border',
  {
    variants: {
      variant: {
        neutral: 'bg-surface-muted text-text-secondary border-border',
        primary: 'bg-primary-soft text-primary-strong border-primary-border',
        success: 'bg-success-soft text-success border-success/20',
        warning: 'bg-warning-soft text-warning border-warning/25',
        danger: 'bg-danger-soft text-danger-strong border-danger/25',
        info: 'bg-info-soft text-info border-info/20',
      },
    },
    defaultVariants: {
      variant: 'neutral',
    },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {
  icon?: ReactNode;
}

/**
 * Semantic status pill. Always pair with clear text (never colour alone).
 */
export function Badge({
  className,
  variant,
  icon,
  children,
  ...props
}: BadgeProps): ReactElement {
  return (
    <span className={cn(badgeVariants({ variant }), className)} {...props}>
      {icon && <span aria-hidden="true" className="shrink-0">{icon}</span>}
      <span>{children}</span>
    </span>
  );
}
