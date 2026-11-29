import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import type { IncidentEvidenceItem } from '../types/rescue';

export interface EvidenceReviewProps {
  items: IncidentEvidenceItem[];
  onToggleInclude: (evidenceId: string, included: boolean) => void;
}

export function EvidenceReview({ items, onToggleInclude }: EvidenceReviewProps): ReactElement {
  const { t } = useTranslation('rescue');

  return (
    <Card>
      <CardHeader>
        <CardTitle as="h2">{t('evidence.title')}</CardTitle>
        <CardDescription>{t('evidence.subtitle')}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {items.length === 0 ? (
          <p className="text-sm text-text-secondary">{t('evidence.empty')}</p>
        ) : (
          items.map((item) => (
            <label
              key={item.id}
              className="flex items-start gap-3 rounded-lg border border-border p-3 cursor-pointer"
            >
              <input
                type="checkbox"
                checked={item.included}
                onChange={(e) => {
                  onToggleInclude(item.id, e.target.checked);
                }}
                className="mt-1 w-4 h-4 accent-primary"
              />
              <div className="space-y-1 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant="neutral">{item.signal_category.replace(/_/g, ' ')}</Badge>
                  <span className="text-xs text-text-secondary">
                    {item.speaker_attribution} · {item.recognition_uncertainty}
                  </span>
                </div>
                <p className="text-sm text-text-primary">{item.redacted_content}</p>
              </div>
            </label>
          ))
        )}
      </CardContent>
    </Card>
  );
}
