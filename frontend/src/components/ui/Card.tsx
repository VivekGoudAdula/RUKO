import type { HTMLAttributes, ReactElement } from 'react';
import { cn } from '@/lib/cn';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  interactive?: boolean;
  muted?: boolean;
}

/**
 * Light-theme surface container with clear border definition.
 */
export function Card({
  className,
  interactive = false,
  muted = false,
  ...props
}: CardProps): ReactElement {
  return (
    <div
      className={cn(
        'rounded-lg border border-border shadow-xs',
        muted ? 'bg-surface-muted' : 'bg-surface',
        interactive && 'transition-shadow hover:shadow-md hover:border-border-strong',
        className,
      )}
      {...props}
    />
  );
}

export function CardHeader({
  className,
  ...props
}: HTMLAttributes<HTMLDivElement>): ReactElement {
  return (
    <div className={cn('flex flex-col space-y-1.5 p-6 pb-3', className)} {...props} />
  );
}

export interface CardTitleProps extends HTMLAttributes<HTMLHeadingElement> {
  as?: 'h2' | 'h3' | 'h4';
}

export function CardTitle({
  as: Tag = 'h3',
  className,
  ...props
}: CardTitleProps): ReactElement {
  return (
    <Tag
      className={cn('font-display text-lg font-semibold leading-snug text-text-primary', className)}
      {...props}
    />
  );
}

export function CardDescription({
  className,
  ...props
}: HTMLAttributes<HTMLParagraphElement>): ReactElement {
  return (
    <p className={cn('text-sm text-text-secondary leading-relaxed', className)} {...props} />
  );
}

export function CardContent({
  className,
  ...props
}: HTMLAttributes<HTMLDivElement>): ReactElement {
  return <div className={cn('p-6 pt-2', className)} {...props} />;
}

export function CardFooter({
  className,
  ...props
}: HTMLAttributes<HTMLDivElement>): ReactElement {
  return (
    <div
      className={cn('flex items-center gap-3 px-6 py-4 border-t border-border', className)}
      {...props}
    />
  );
}
