import type { ReactElement, ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { cn } from '@/lib/cn';

export interface LargeActionTileProps {
  icon: ReactNode;
  heading: string;
  description: string;
  to?: string;
  onClick?: () => void;
  disabled?: boolean;
  className?: string;
}

/**
 * Large elder-friendly tile supporting either router link or button semantics.
 */
export function LargeActionTile({
  icon,
  heading,
  description,
  to,
  onClick,
  disabled = false,
  className,
}: LargeActionTileProps): ReactElement {
  const baseClass = cn(
    'w-full min-h-[88px] rounded-xl border-2 border-border bg-surface p-5',
    'flex items-start gap-4 text-left transition-colors',
    'focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary focus-visible:ring-offset-2',
    !disabled && 'hover:border-primary hover:bg-primary-soft/30 cursor-pointer',
    disabled && 'opacity-60 cursor-not-allowed',
    className,
  );

  const inner = (
    <>
      <span
        aria-hidden="true"
        className="w-12 h-12 rounded-lg bg-primary-soft text-primary flex items-center justify-center shrink-0"
      >
        {icon}
      </span>
      <span className="space-y-1 min-w-0">
        <span className="block font-display text-lg font-bold text-text-primary">
          {heading}
        </span>
        <span className="block text-base text-text-secondary leading-snug">
          {description}
        </span>
      </span>
    </>
  );

  if (to && !disabled) {
    return (
      <Link to={to} className={baseClass}>
        {inner}
      </Link>
    );
  }

  return (
    <button type="button" disabled={disabled} onClick={onClick} className={baseClass}>
      {inner}
    </button>
  );
}
