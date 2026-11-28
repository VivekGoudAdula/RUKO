import { useEffect, useRef, type ReactElement, type ReactNode } from 'react';
import * as RadixDialog from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import { cn } from '@/lib/cn';

export interface DialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  children: ReactNode;
  footer?: ReactNode;
  closeLabel?: string;
}

/**
 * Accessible modal dialog built on Radix UI Dialog.
 * Handles focus trapping, Escape key, backdrop interaction blocking,
 * and focus restoration on close.
 */
export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
  closeLabel = 'Close dialog',
}: DialogProps): ReactElement {
  const returnFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (open && document.activeElement instanceof HTMLElement) {
      returnFocusRef.current = document.activeElement;
    }
  }, [open]);

  return (
    <RadixDialog.Root open={open} onOpenChange={onOpenChange}>
      <RadixDialog.Portal>
        <RadixDialog.Overlay
          className="fixed inset-0 z-50 bg-text-primary/40 backdrop-blur-[1px]"
        />
        <RadixDialog.Content
          onCloseAutoFocus={(event) => {
            if (returnFocusRef.current) {
              event.preventDefault();
              returnFocusRef.current.focus();
            }
          }}
          className={cn(
            'fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2',
            'rounded-xl border border-border bg-surface p-6 shadow-md',
            'focus:outline-none',
          )}
        >
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-1.5">
              <RadixDialog.Title className="font-display text-xl font-semibold text-text-primary">
                {title}
              </RadixDialog.Title>
              {description && (
                <RadixDialog.Description className="text-sm text-text-secondary leading-relaxed">
                  {description}
                </RadixDialog.Description>
              )}
            </div>
            <RadixDialog.Close
              aria-label={closeLabel}
              className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-md text-text-secondary hover:bg-surface-muted hover:text-text-primary"
            >
              <X className="w-5 h-5" aria-hidden="true" />
            </RadixDialog.Close>
          </div>

          <div className="mt-4">{children}</div>

          {footer && (
            <div className="mt-6 flex flex-wrap items-center justify-end gap-3">
              {footer}
            </div>
          )}
        </RadixDialog.Content>
      </RadixDialog.Portal>
    </RadixDialog.Root>
  );
}
