import type { ReactElement, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export interface PageContainerProps {
  children: ReactNode;
  size?: 'narrow' | 'default' | 'wide';
  className?: string;
}

const WIDTH_CLASSES = {
  narrow: 'max-w-3xl',
  default: 'max-w-5xl',
  wide: 'max-w-[1280px]',
} as const;

/**
 * Consistent responsive page container.
 */
export function PageContainer({
  children,
  size = 'wide',
  className,
}: PageContainerProps): ReactElement {
  return (
    <div
      className={cn(
        'mx-auto w-full px-4 sm:px-6 lg:px-8',
        WIDTH_CLASSES[size],
        className,
      )}
    >
      {children}
    </div>
  );
}
