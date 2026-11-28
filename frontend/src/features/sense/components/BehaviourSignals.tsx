import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/Badge';

export interface BehaviourSignalsProps {
  signals: string[];
}

/**
 * Displays detected psychological coercion signals as calm, readable badges.
 */
export function BehaviourSignals({ signals }: BehaviourSignalsProps): ReactElement | null {
  const { t } = useTranslation('sense');

  if (signals.length === 0) {
    return null;
  }

  return (
    <div className="space-y-1.5">
      <p className="text-xs font-medium text-text-secondary uppercase tracking-wide">
        {t('panel.signalsHeading')}
      </p>
      <div className="flex flex-wrap gap-2">
        {signals.map((signal) => (
          <Badge key={signal} variant="warning">
            {t(`signals.${signal}`, { defaultValue: signal.replace(/_/g, ' ') })}
          </Badge>
        ))}
      </div>
    </div>
  );
}
