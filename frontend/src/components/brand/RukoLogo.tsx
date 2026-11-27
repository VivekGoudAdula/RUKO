import type { ReactElement } from 'react';
import { cn } from '@/lib/cn';
import { RukoSymbol } from './RukoSymbol';

export interface RukoLogoProps {
  size?: 'sm' | 'md' | 'lg';
  variant?: 'brand' | 'monochrome' | 'inverse';
  showWordmark?: boolean;
  className?: string;
}

const SIZE_MAP = {
  sm: { icon: 28, text: 'text-xl' },
  md: { icon: 36, text: 'text-2xl' },
  lg: { icon: 44, text: 'text-3xl' },
} as const;

/**
 * RUKO brand lockup combining the shield-waveform symbol and `ruko.` wordmark.
 */
export function RukoLogo({
  size = 'md',
  variant = 'brand',
  showWordmark = true,
  className,
}: RukoLogoProps): ReactElement {
  const dims = SIZE_MAP[size];
  const textColor =
    variant === 'brand'
      ? 'text-primary-strong'
      : variant === 'inverse'
        ? 'text-white'
        : 'text-text-primary';

  return (
    <span
      className={cn('inline-flex items-center gap-2.5 select-none', className)}
    >
      <RukoSymbol size={dims.icon} variant={variant} />
      {showWordmark && (
        <span
          className={cn(
            'font-display font-extrabold tracking-tight leading-none',
            dims.text,
            textColor,
          )}
        >
          ruko<span className={variant === 'inverse' ? 'text-white' : 'text-primary'}>.</span>
        </span>
      )}
    </span>
  );
}
