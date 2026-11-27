import { forwardRef, useId, type InputHTMLAttributes, type ReactElement } from 'react';
import { cn } from '@/lib/cn';

export interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: string;
  description?: string;
}

/**
 * Accessible checkbox with visible label and comfortable touch target.
 */
export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(
  ({ id, label, description, className, disabled, ...props }, ref): ReactElement => {
    const generatedId = useId();
    const checkboxId = id ?? generatedId;
    const descId = description ? `${checkboxId}-desc` : undefined;

    return (
      <div className="flex items-start gap-3">
        <input
          ref={ref}
          id={checkboxId}
          type="checkbox"
          disabled={disabled}
          aria-describedby={descId}
          className={cn(
            'mt-0.5 h-5 w-5 min-h-[20px] min-w-[20px] shrink-0 rounded border-border-strong',
            'accent-primary cursor-pointer disabled:cursor-not-allowed disabled:opacity-50',
            className,
          )}
          {...props}
        />
        <div className="space-y-0.5">
          <label
            htmlFor={checkboxId}
            className={cn(
              'block text-base font-medium text-text-primary cursor-pointer',
              disabled && 'text-text-muted cursor-not-allowed',
            )}
          >
            {label}
          </label>
          {description && (
            <p id={descId} className="text-sm text-text-secondary">
              {description}
            </p>
          )}
        </div>
      </div>
    );
  },
);

Checkbox.displayName = 'Checkbox';
