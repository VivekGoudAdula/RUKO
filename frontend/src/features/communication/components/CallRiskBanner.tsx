import type { ReactElement } from 'react';
import { AlertTriangle, ShieldAlert, ShieldOff, Volume2 } from 'lucide-react';
import type { ScreenRiskPresentation } from '@/features/sense/utils/riskVisualState';
import { cn } from '@/lib/cn';

export interface CallRiskBannerProps {
  presentation: ScreenRiskPresentation;
  isPlayingWarning: boolean;
}

/**
 * Clean, high-contrast contextual warning card rendered during elevated, high-risk,
 * or unavailable monitoring states.
 */
export function CallRiskBanner({
  presentation,
  isPlayingWarning,
}: CallRiskBannerProps): ReactElement {
  return (
    <div
      role={presentation.tone === 'high' ? 'alert' : 'status'}
      className={cn(
        'w-full rounded-2xl border-2 p-5 shadow-sm space-y-2 text-left bg-white',
        presentation.tone === 'high'
          ? 'border-red-500 text-red-950'
          : presentation.tone === 'elevated'
            ? 'border-amber-400 text-amber-950'
            : 'border-slate-300 text-slate-900',
      )}
    >
      <div className="flex items-center gap-2.5 font-display text-xl font-bold">
        {presentation.tone === 'high' ? (
          <ShieldAlert className="w-6 h-6 text-red-600 shrink-0" aria-hidden="true" />
        ) : presentation.tone === 'elevated' ? (
          <AlertTriangle className="w-6 h-6 text-amber-600 shrink-0" aria-hidden="true" />
        ) : (
          <ShieldOff className="w-6 h-6 text-slate-600 shrink-0" aria-hidden="true" />
        )}
        <span>{presentation.headline}</span>
      </div>
      <p className="text-base font-medium leading-relaxed">{presentation.instruction}</p>
      {isPlayingWarning && (
        <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary-strong pt-1">
          <Volume2 className="w-4 h-4" aria-hidden="true" />
          <span>Speaking safety warning…</span>
        </p>
      )}
    </div>
  );
}
