import { useEffect, useRef, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/cn';
import { LanguageSelector } from './LanguageSelector';

export interface NavItem {
  label: string;
  to: string;
  current?: boolean;
}

export interface MobileMenuProps {
  open: boolean;
  onClose: () => void;
  items: NavItem[];
  returnFocusRef?: React.RefObject<HTMLButtonElement | null>;
  onLogout?: (() => void) | undefined;
}

/**
 * Accessible mobile navigation drawer.
 * Handles Escape key, focuses close button on open, and restores focus on close.
 */
export function MobileMenu({
  open,
  onClose,
  items,
  returnFocusRef,
  onLogout,
}: MobileMenuProps): ReactElement | null {
  const { t } = useTranslation('navigation');
  const closeBtnRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    closeBtnRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') {
        onClose();
        returnFocusRef?.current?.focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [open, onClose, returnFocusRef]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 lg:hidden"
      role="dialog"
      aria-modal="true"
      aria-label={t('mainNavLabel')}
    >
      <div
        className="fixed inset-0 bg-text-primary/35"
        aria-hidden="true"
        onClick={() => {
          onClose();
          returnFocusRef?.current?.focus();
        }}
      />

      <div className="fixed inset-y-0 right-0 w-full max-w-xs bg-surface border-l border-border p-5 shadow-md flex flex-col gap-6 overflow-y-auto">
        <div className="flex items-center justify-between">
          <span className="font-display text-lg font-bold text-primary-strong">
            ruko.
          </span>
          <button
            ref={closeBtnRef}
            type="button"
            aria-label={t('menu.close')}
            onClick={() => {
              onClose();
              returnFocusRef?.current?.focus();
            }}
            className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-md text-text-secondary hover:bg-surface-muted hover:text-text-primary"
          >
            <X className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>

        <nav aria-label={t('mainNavLabel')} className="flex flex-col gap-1.5">
          {items.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              aria-current={item.current ? 'page' : undefined}
              onClick={onClose}
              className={cn(
                'min-h-[44px] flex items-center rounded-md px-3.5 py-2.5 text-base font-medium transition-colors',
                item.current
                  ? 'bg-primary-soft text-primary-strong font-semibold'
                  : 'text-text-primary hover:bg-surface-muted',
              )}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="pt-4 border-t border-border space-y-3">
          <LanguageSelector id="mobile-language-select" className="w-full" />
          {onLogout && (
            <button
              type="button"
              onClick={() => {
                onClose();
                onLogout();
              }}
              className="w-full min-h-[44px] rounded-md border border-border bg-surface px-3.5 py-2 text-base font-medium text-text-primary hover:bg-surface-muted"
            >
              {t('links.logout')}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
