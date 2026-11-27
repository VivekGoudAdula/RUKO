import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/cn';
import { Spinner } from './Spinner';

const buttonVariants = cva(
  [
    'inline-flex items-center justify-center gap-2 font-medium',
    'rounded-md transition-colors cursor-pointer select-none',
    'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-2',
    'disabled:opacity-50 disabled:cursor-not-allowed',
  ].join(' '),
  {
    variants: {
      variant: {
        primary: 'bg-primary text-text-inverse hover:bg-primary-hover active:bg-primary-active',
        secondary: 'bg-primary-soft text-primary-strong border border-primary-border hover:bg-primary-border/40',
        outline: 'bg-surface text-text-primary border border-border-strong hover:bg-surface-muted',
        ghost: 'bg-transparent text-text-primary hover:bg-surface-muted',
        destructive: 'bg-danger text-text-inverse hover:bg-danger-strong',
      },
      size: {
        sm: 'min-h-[44px] px-3.5 py-2 text-sm',
        default: 'min-h-[44px] px-5 py-2.5 text-base',
        lg: 'min-h-[48px] px-6 py-3 text-base',
        elder: 'min-h-[56px] px-7 py-3.5 text-lg font-semibold rounded-lg',
      },
      fullWidth: {
        true: 'w-full',
        false: '',
      },
    },
    defaultVariants: {
      variant: 'primary',
      size: 'default',
      fullWidth: false,
    },
  },
);

export interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  /** Shows spinner, disables interaction, and sets aria-busy. */
  loading?: boolean;
  /** Accessible text announced while loading. */
  loadingText?: string;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
}

/**
 * Accessible RUKO button primitive.
 * Defaults to `type="button"` to prevent accidental form submission.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className,
      variant,
      size,
      fullWidth,
      type = 'button',
      loading = false,
      loadingText,
      disabled,
      leftIcon,
      rightIcon,
      children,
      onClick,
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
        onClick={(event) => {
          if (isDisabled) {
            event.preventDefault();
            return;
          }
          onClick?.(event);
        }}
        className={cn(buttonVariants({ variant, size, fullWidth }), className)}
        {...props}
      >
        {loading ? (
          <>
            <Spinner size="sm" decorative />
            <span>{loadingText ?? children}</span>
          </>
        ) : (
          <>
            {leftIcon && <span aria-hidden="true" className="shrink-0">{leftIcon}</span>}
            <span>{children}</span>
            {rightIcon && <span aria-hidden="true" className="shrink-0">{rightIcon}</span>}
          </>
        )}
      </button>
    );
  },
);

Button.displayName = 'Button';
