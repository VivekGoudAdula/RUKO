import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { RiskIndicator, type RiskLevel as UiRiskLevel } from '@/components/safety/RiskIndicator';
import { SafetyInstructionCard } from '@/components/safety/SafetyInstructionCard';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import type { RiskAssessment, SenseRiskLevel, SenseStatus } from '../types/sense';
import { BehaviourSignals } from './BehaviourSignals';
import { RiskEvidence } from './RiskEvidence';

export interface LiveRiskPanelProps {
  assessment: RiskAssessment | null;
  senseStatus: SenseStatus | null;
}

function mapRiskLevel(level: SenseRiskLevel): UiRiskLevel {
  if (level === 'low') return 'low_detected';
  return level;
}

/**
 * Live Ruko Sense coercion indicator panel for /call/:callId and /protect/listen.
 * Uses non-accusatory heuristic wording and keeps evidence expandable.
 */
export function LiveRiskPanel({ assessment, senseStatus }: LiveRiskPanelProps): ReactElement {
  const { t } = useTranslation('sense');

  const level: SenseRiskLevel = assessment?.risk_level ?? 'low';
  const uiLevel = mapRiskLevel(level);
  const label = t(`levels.${level}`);
  const explanation = assessment
    ? t(`explanations.${level}`, { defaultValue: assessment.explanation })
    : t('panel.waitingExplanation');

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-display text-lg font-semibold text-text-primary">
            {t('panel.title')}
          </h2>
          <div className="flex flex-wrap items-center gap-2">
            {assessment && (
              <Badge variant={level === 'high' ? 'danger' : level === 'elevated' ? 'warning' : 'neutral'}>
                {t('panel.heuristicScore', { score: assessment.risk_score })}
              </Badge>
            )}
            {senseStatus && (
              <Badge variant={senseStatus.status === 'available' ? 'success' : 'neutral'}>
                {t(`engineStatus.${senseStatus.status}`)}
              </Badge>
            )}
          </div>
        </div>
        <CardDescription>{t('panel.subtitle')}</CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        <RiskIndicator level={uiLevel} label={label} explanation={explanation} />

        {level === 'elevated' && (
          <SafetyInstructionCard
            severity="standard"
            title={t('guidance.elevatedTitle')}
            instruction={t('guidance.elevatedBody')}
          />
        )}

        {level === 'high' && (
          <SafetyInstructionCard
            severity="urgent"
            title={t('guidance.highTitle')}
            instruction={t('guidance.highBody')}
          />
        )}

        {assessment && (
          <div className="flex flex-wrap gap-2 text-xs text-text-secondary">
            <span>
              {t('panel.qualityLabel')}: {t(`quality.${assessment.analysis_quality}`)}
            </span>
            <span>·</span>
            <span>
              {t('panel.speakerLabel')}: {t(`speaker.${assessment.speaker_attribution}`)}
            </span>
          </div>
        )}

        {assessment && <BehaviourSignals signals={assessment.signals} />}
        {assessment && <RiskEvidence evidence={assessment.evidence} />}
      </CardContent>
    </Card>
  );
}
