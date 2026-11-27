import type { HTMLAttributes, ReactElement } from 'react';
import { cn } from '@/lib/cn';

export interface SkeletonProps extends HTMLAttributes<HTMLDivElement> {
  width?: string;
  height?: string;
}

/**
 * Reduced-motion-safe loading placeholder.
 */
export function Skeleton({
  className,
  style,
  width,
  height,
  ...props
}: SkeletonProps): ReactElement {
  return (
    <div
      aria-hidden="true"
      className={cn('rounded-md bg-surface-muted motion-safe:animate-pulse', className)}
      style={{ width, height, ...style }}
      {...props}
    />
  );
}
