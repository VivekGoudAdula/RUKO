import { forwardRef, useId, type ReactElement, type SelectHTMLAttributes } from 'react';
import { ChevronDown } from 'lucide-react';
import { cn } from '@/lib/cn';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  options: SelectOption[];
  description?: string;
  error?: string;
  hideLabel?: boolean;
}

/**
 * Accessible native select control supporting long regional-language labels.
 */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  (
    {
      id,
      label,
      options,
      description,
      error,
      hideLabel = false,
      className,
      disabled,
      ...props
    },
    ref,
  ): ReactElement => {
    const generatedId = useId();
    const selectId = id ?? generatedId;
    const descId = description ? `${selectId}-desc` : undefined;
    const errId = error ? `${selectId}-err` : undefined;
    const describedBy = [descId, errId].filter(Boolean).join(' ') || undefined;

    return (
      <div className="space-y-1.5">
        <label
          htmlFor={selectId}
          className={cn(
            'block text-sm font-medium text-text-primary',
            hideLabel && 'sr-only',
          )}
        >
          {label}
        </label>

        {description && (
          <p id={descId} className="text-sm text-text-secondary">
            {description}
          </p>
        )}

        <div className="relative">
          <select
            ref={ref}
            id={selectId}
            disabled={disabled}
            aria-invalid={error ? true : undefined}
            aria-describedby={describedBy}
            className={cn(
              'w-full min-h-[44px] appearance-none rounded-md border bg-surface pl-3.5 pr-10 py-2',
              'text-base text-text-primary cursor-pointer',
              'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-1',
              'disabled:bg-surface-muted disabled:text-text-muted disabled:cursor-not-allowed',
              error ? 'border-danger' : 'border-border-strong',
              className,
            )}
            {...props}
          >
            {options.map((opt) => (
              <option key={opt.value} value={opt.value} disabled={opt.disabled}>
                {opt.label}
              </option>
            ))}
          </select>
          <ChevronDown
            aria-hidden="true"
            className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary"
          />
        </div>

        {error && (
          <p id={errId} role="alert" className="text-sm font-medium text-danger">
            {error}
          </p>
        )}
      </div>
    );
  },
);

Select.displayName = 'Select';
