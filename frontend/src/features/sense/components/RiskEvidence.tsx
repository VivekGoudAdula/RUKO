import { useState, type ReactElement } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/Button';
import type { SignalEvidence } from '../types/sense';

export interface RiskEvidenceProps {
  evidence: SignalEvidence[];
}

/**
 * Expandable evidence drawer keeping the main elder-facing view uncluttered.
 */
export function RiskEvidence({ evidence }: RiskEvidenceProps): ReactElement | null {
  const { t } = useTranslation('sense');
  const [expanded, setExpanded] = useState(false);

  const visibleEvidence = evidence.filter((item) => !item.negated_or_educational);
  if (visibleEvidence.length === 0) {
    return null;
  }

  return (
    <div className="border-t border-border pt-3 space-y-2">
      <Button
        type="button"
        variant="ghost"
        size="sm"
        onClick={() => {
          setExpanded((prev) => !prev);
        }}
        rightIcon={expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
      >
        {expanded
          ? t('panel.hideEvidence')
          : t('panel.showEvidence', { count: visibleEvidence.length })}
      </Button>

      {expanded && (
        <ul className="space-y-2" aria-label={t('panel.evidenceListLabel')}>
          {visibleEvidence.map((item) => (
            <li
              key={`${item.segment_id}-${item.signal}`}
              className="rounded-lg border border-border bg-surface-muted p-3 text-sm space-y-1"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-text-primary">
                  {t(`signals.${item.signal}`, { defaultValue: item.signal.replace(/_/g, ' ') })}
                </span>
                <span className="text-xs text-text-secondary">
                  {t(`speaker.${item.speaker}`, { defaultValue: item.speaker })} · {item.language}
                </span>
              </div>
              <p className="text-text-primary italic">&ldquo;{item.matched_text}&rdquo;</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
