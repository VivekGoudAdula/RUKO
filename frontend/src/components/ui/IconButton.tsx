import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/cn';
import { Spinner } from './Spinner';

const iconButtonVariants = cva(
  [
    'inline-flex items-center justify-center rounded-md transition-colors cursor-pointer',
    'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-2',
    'disabled:opacity-50 disabled:cursor-not-allowed',
  ].join(' '),
  {
    variants: {
      variant: {
        primary: 'bg-primary text-text-inverse hover:bg-primary-hover',
        outline: 'bg-surface text-text-primary border border-border-strong hover:bg-surface-muted',
        ghost: 'bg-transparent text-text-secondary hover:bg-surface-muted hover:text-text-primary',
      },
      size: {
        default: 'min-h-[44px] min-w-[44px] p-2.5',
        elder: 'min-h-[52px] min-w-[52px] p-3',
      },
    },
    defaultVariants: {
      variant: 'ghost',
      size: 'default',
    },
  },
);

export interface IconButtonProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label'>,
    VariantProps<typeof iconButtonVariants> {
  /** Required accessible label for screen readers. */
  'aria-label': string;
  icon: ReactNode;
  loading?: boolean;
}

/**
 * Icon-only button requiring an explicit `aria-label`.
 */
export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(
  (
    {
      className,
      variant,
      size,
      type = 'button',
      loading = false,
      disabled,
      icon,
      ...props
    },
    ref,
  ) => {
    const isDisabled = Boolean(disabled) || loading;

    return (
      <button
        ref={ref}
        type={type}
        disabled={isDisabled}
        aria-busy={loading || undefined}
        className={cn(iconButtonVariants({ variant, size }), className)}
        {...props}
      >
        {loading ? (
          <Spinner size="sm" decorative />
        ) : (
          <span aria-hidden="true" className="inline-flex items-center justify-center">
            {icon}
          </span>
        )}
      </button>
    );
  },
);

IconButton.displayName = 'IconButton';
