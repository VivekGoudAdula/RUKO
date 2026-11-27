import type { ReactElement } from 'react';
import { cn } from '@/lib/cn';

export interface RukoSymbolProps {
  /** Width and height in pixels or CSS class. */
  size?: number;
  /** Colour variant: teal brand or monochrome. */
  variant?: 'brand' | 'monochrome' | 'inverse';
  className?: string;
}

/**
 * Original RUKO shield + voice waveform SVG mark.
 * Purely decorative when paired with visible wordmark text.
 */
export function RukoSymbol({
  size = 36,
  variant = 'brand',
  className,
}: RukoSymbolProps): ReactElement {
  const shieldFill =
    variant === 'brand'
      ? '#087F6D'
      : variant === 'inverse'
        ? '#FFFFFF'
        : '#172B36';

  const waveStroke =
    variant === 'inverse' ? '#087F6D' : '#FFFFFF';

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className={cn('shrink-0', className)}
    >
      {/* Geometric protection shield */}
      <path
        d="M20 3L6 8.6V19.2C6 27.95 11.96 36.02 20 38C28.04 36.02 34 27.95 34 19.2V8.6L20 3Z"
        fill={shieldFill}
      />
      {/* Minimal voice waveform bars inside shield */}
      <rect x="13" y="17.5" width="2.5" height="6" rx="1.25" fill={waveStroke} />
      <rect x="18.75" y="12.5" width="2.5" height="16" rx="1.25" fill={waveStroke} />
      <rect x="24.5" y="15.5" width="2.5" height="10" rx="1.25" fill={waveStroke} />
    </svg>
  );
}
