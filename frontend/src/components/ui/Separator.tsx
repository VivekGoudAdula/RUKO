import type { HTMLAttributes, ReactElement } from 'react';
import { cn } from '@/lib/cn';

export interface SeparatorProps extends HTMLAttributes<HTMLHRElement> {
  orientation?: 'horizontal' | 'vertical';
}

/**
 * Visual and semantic divider.
 */
export function Separator({
  orientation = 'horizontal',
  className,
  ...props
}: SeparatorProps): ReactElement {
  if (orientation === 'vertical') {
    return (
      <div
        role="separator"
        aria-orientation="vertical"
        className={cn('w-px self-stretch bg-border', className)}
        {...props}
      />
    );
  }
  return (
    <hr
      className={cn('border-0 border-t border-border w-full', className)}
      {...props}
    />
  );
}
