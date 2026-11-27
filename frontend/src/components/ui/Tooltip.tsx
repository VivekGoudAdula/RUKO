import { useId, useState, type ReactElement, type ReactNode } from 'react';
import { cn } from '@/lib/cn';

export interface TooltipProps {
  content: string;
  children: ReactNode;
  className?: string;
}

/**
 * Lightweight hover/focus tooltip.
 * Critical information must never depend exclusively on tooltips.
 */
export function Tooltip({ content, children, className }: TooltipProps): ReactElement {
  const [open, setOpen] = useState(false);
  const tooltipId = useId();

  return (
    <span
      className={cn('relative inline-flex', className)}
      onMouseEnter={() => { setOpen(true); }}
      onMouseLeave={() => { setOpen(false); }}
      onFocus={() => { setOpen(true); }}
      onBlur={() => { setOpen(false); }}
    >
      <span aria-describedby={open ? tooltipId : undefined}>{children}</span>
      {open && (
        <span
          id={tooltipId}
          role="tooltip"
          className="pointer-events-none absolute bottom-full left-1/2 z-40 mb-2 -translate-x-1/2 whitespace-nowrap rounded-md border border-border bg-text-primary px-2.5 py-1 text-xs font-medium text-text-inverse shadow-sm"
        >
          {content}
        </span>
      )}
    </span>
  );
}
