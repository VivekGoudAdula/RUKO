import type { ReactElement } from 'react';
import { Volume2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { SafetyInstructionCard } from '@/components/safety/SafetyInstructionCard';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import type { InterventionRequest, PlaybackStatus } from '../types/interrupt';
import { WarningControls } from './WarningControls';

export interface InterventionPanelProps {
  intervention: InterventionRequest | null;
  playbackStatus: PlaybackStatus;
  acknowledged: boolean;
  supportRecommended: boolean;
  spokenEnabled: boolean;
  volume: number;
  warningLocale: string;
  isSpeakerphoneMode?: boolean;
  onEnableAudio: () => void;
  onAcknowledge: () => void;
  onRepeat: () => void;
  onStopWarning: () => void;
  onToggleSpoken: (enabled: boolean) => void;
  onVolumeChange: (volume: number) => void;
  onLocaleChange: (locale: string) => void;
}

/**
 * Displays active Ruko Interrupt safety instructions, playback status,
 * autoplay recovery, and elder controls on /call/:callId and /protect/listen.
 */
export function InterventionPanel({
  intervention,
  playbackStatus,
  acknowledged,
  supportRecommended,
  spokenEnabled,
  volume,
  warningLocale,
  isSpeakerphoneMode = false,
  onEnableAudio,
  onAcknowledge,
  onRepeat,
  onStopWarning,
  onToggleSpoken,
  onVolumeChange,
  onLocaleChange,
}: InterventionPanelProps): ReactElement {
  const { t } = useTranslation('interrupt');

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-display text-lg font-semibold text-text-primary">
            {t('panel.title')}
          </h2>
          <Badge variant={playbackStatus === 'playing' ? 'warning' : 'neutral'}>
            {t(`playback.${playbackStatus}`)}
          </Badge>
        </div>
        <CardDescription>{t('panel.subtitle')}</CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {playbackStatus === 'blocked' && (
          <Alert variant="warning" title={t('audio.blockedTitle')}>
            <div className="space-y-2">
              <p>{t('audio.blockedBody')}</p>
              <Button
                type="button"
                size="sm"
                leftIcon={<Volume2 className="w-4 h-4" />}
                onClick={onEnableAudio}
              >
                {t('audio.enableButton')}
              </Button>
            </div>
          </Alert>
        )}

        {playbackStatus === 'unavailable' && (
          <Alert variant="info" title={t('audio.unavailableTitle')}>
            {t('audio.unavailableBody')}
          </Alert>
        )}

        {intervention ? (
          <SafetyInstructionCard
            severity={intervention.severity === 'high' ? 'urgent' : 'standard'}
            title={intervention.title}
            instruction={intervention.instruction}
          />
        ) : (
          <p className="text-sm text-text-secondary">{t('panel.standby')}</p>
        )}

        {acknowledged && (
          <p className="text-xs text-text-secondary">{t('panel.acknowledgedNote')}</p>
        )}

        {supportRecommended && (
          <Alert variant="warning" title={t('support.title')}>
            {t('support.body')}
          </Alert>
        )}

        {isSpeakerphoneMode && intervention && (
          <p className="text-xs text-text-secondary">{t('panel.speakerphoneLimitation')}</p>
        )}

        <WarningControls
          hasIntervention={Boolean(intervention)}
          isPlaying={playbackStatus === 'playing'}
          acknowledged={acknowledged}
          spokenEnabled={spokenEnabled}
          volume={volume}
          warningLocale={warningLocale}
          onAcknowledge={onAcknowledge}
          onRepeat={onRepeat}
          onStopWarning={onStopWarning}
          onToggleSpoken={onToggleSpoken}
          onVolumeChange={onVolumeChange}
          onLocaleChange={onLocaleChange}
        />
      </CardContent>
    </Card>
  );
}
