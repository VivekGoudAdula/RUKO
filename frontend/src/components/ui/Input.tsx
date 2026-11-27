import { forwardRef, useId, type InputHTMLAttributes, type ReactElement } from 'react';
import { cn } from '@/lib/cn';

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  description?: string;
  error?: string;
}

/**
 * Accessible text input with visible label, optional description,
 * and error announcement.
 */
export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ id, label, description, error, required, className, disabled, ...props }, ref): ReactElement => {
    const generatedId = useId();
    const inputId = id ?? generatedId;
    const descId = description ? `${inputId}-desc` : undefined;
    const errId = error ? `${inputId}-err` : undefined;
    const describedBy = [descId, errId].filter(Boolean).join(' ') || undefined;

    return (
      <div className="space-y-1.5 w-full">
        <label
          htmlFor={inputId}
          className="block text-sm font-medium text-text-primary"
        >
          {label}
          {required && (
            <span className="text-danger ml-1" aria-hidden="true">
              *
            </span>
          )}
        </label>

        {description && (
          <p id={descId} className="text-sm text-text-secondary">
            {description}
          </p>
        )}

        <input
          ref={ref}
          id={inputId}
          required={required}
          disabled={disabled}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          className={cn(
            'w-full min-h-[44px] rounded-md border bg-surface px-3.5 py-2 text-base text-text-primary',
            'placeholder:text-text-muted transition-colors',
            'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-1',
            'disabled:bg-surface-muted disabled:text-text-muted disabled:cursor-not-allowed',
            error ? 'border-danger focus-visible:ring-danger' : 'border-border-strong',
            className,
          )}
          {...props}
        />

        {error && (
          <p id={errId} role="alert" className="text-sm font-medium text-danger">
            {error}
          </p>
        )}
      </div>
    );
  },
);

Input.displayName = 'Input';
