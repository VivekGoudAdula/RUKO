import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import type { TimelineEvent } from '../types/guardian';

export interface SafetyTimelineProps {
  events: TimelineEvent[];
}

export function SafetyTimeline({ events }: SafetyTimelineProps): ReactElement {
  const { t } = useTranslation('guardian');

  if (events.length === 0) {
    return <p className="text-sm text-text-secondary">{t('timeline.empty')}</p>;
  }

  return (
    <ol className="space-y-2 border-l-2 border-border pl-4">
      {events.map((ev) => (
        <li key={ev.id} className="space-y-0.5 text-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-medium text-text-primary">
              {t(`timeline.codes.${ev.summary_code}`, {
                defaultValue: ev.summary_code.replace(/_/g, ' '),
              })}
            </span>
            <span className="text-xs text-text-secondary">
              {new Date(ev.created_at).toLocaleTimeString()}
            </span>
          </div>
          {ev.detail_code && (
            <p className="text-xs text-text-secondary">{ev.detail_code.replace(/_/g, ' ')}</p>
          )}
        </li>
      ))}
    </ol>
  );
}
