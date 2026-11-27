import type { ButtonHTMLAttributes, ReactElement, ReactNode } from 'react';
import { cn } from '@/lib/cn';
import { Spinner } from '@/components/ui/Spinner';

export interface ElderActionButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  label: string;
  supportingText?: string;
  icon?: ReactNode;
  variant?: 'primary' | 'secondary' | 'danger';
  loading?: boolean;
}

/**
 * Extra-large, verb-first action button designed for elderly users.
 * Exceeds standard touch target minimums (min-height 64px).
 */
export function ElderActionButton({
  label,
  supportingText,
  icon,
  variant = 'primary',
  loading = false,
  disabled,
  className,
  type = 'button',
  ...props
}: ElderActionButtonProps): ReactElement {
  const variantClasses =
    variant === 'primary'
      ? 'bg-primary text-text-inverse hover:bg-primary-hover'
      : variant === 'danger'
        ? 'bg-danger text-text-inverse hover:bg-danger-strong'
        : 'bg-surface text-text-primary border-2 border-border-strong hover:bg-surface-muted';

  const isDisabled = Boolean(disabled) || loading;

  return (
    <button
      type={type}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      className={cn(
        'w-full min-h-[64px] rounded-xl px-6 py-4 flex items-center gap-4 text-left transition-colors cursor-pointer',
        'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-2',
        'disabled:opacity-55 disabled:cursor-not-allowed',
        variantClasses,
        className,
      )}
      {...props}
    >
      <span aria-hidden="true" className="shrink-0">
        {loading ? <Spinner size="md" decorative /> : icon}
      </span>
      <span className="flex-1 min-w-0">
        <span className="block font-display text-xl font-bold leading-snug">{label}</span>
        {supportingText && (
          <span className="block text-sm mt-0.5 leading-snug">{supportingText}</span>
        )}
      </span>
    </button>
  );
}
