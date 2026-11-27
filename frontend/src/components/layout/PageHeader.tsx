import type { ReactElement, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export interface PageHeaderProps {
  title: string;
  description?: string;
  breadcrumb?: ReactNode;
  actions?: ReactNode;
  className?: string;
}

/**
 * Reusable page heading block.
 */
export function PageHeader({
  title,
  description,
  breadcrumb,
  actions,
  className,
}: PageHeaderProps): ReactElement {
  return (
    <div
      className={cn(
        'flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-6 border-b border-border',
        className,
      )}
    >
      <div className="space-y-1.5 min-w-0">
        {breadcrumb && <div className="text-sm text-text-secondary">{breadcrumb}</div>}
        <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-tight text-text-primary">
          {title}
        </h1>
        {description && (
          <p className="text-base text-text-secondary max-w-2xl leading-relaxed">
            {description}
          </p>
        )}
      </div>

      {actions && <div className="flex flex-wrap items-center gap-3 shrink-0">{actions}</div>}
    </div>
  );
}
