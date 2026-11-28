import type { ReactElement } from 'react';
import { CheckCircle2, RotateCcw, Volume2, VolumeX } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/Button';

export interface WarningControlsProps {
  hasIntervention: boolean;
  isPlaying: boolean;
  acknowledged: boolean;
  spokenEnabled: boolean;
  volume: number;
  warningLocale: string;
  onAcknowledge: () => void;
  onRepeat: () => void;
  onStopWarning: () => void;
  onToggleSpoken: (enabled: boolean) => void;
  onVolumeChange: (volume: number) => void;
  onLocaleChange: (locale: string) => void;
}

const WARNING_LOCALES = [
  { value: 'en-IN', label: 'English' },
  { value: 'hi-IN', label: 'हिंदी' },
  { value: 'te-IN', label: 'తెలుగు' },
  { value: 'ta-IN', label: 'தமிழ்' },
  { value: 'bn-IN', label: 'বাংলা' },
];

/**
 * Elder-accessible intervention controls for acknowledging, repeating, stopping,
 * and configuring spoken safety warnings without disabling risk detection.
 */
export function WarningControls({
  hasIntervention,
  isPlaying,
  acknowledged,
  spokenEnabled,
  volume,
  warningLocale,
  onAcknowledge,
  onRepeat,
  onStopWarning,
  onToggleSpoken,
  onVolumeChange,
  onLocaleChange,
}: WarningControlsProps): ReactElement {
  const { t } = useTranslation('interrupt');

  return (
    <div className="space-y-3 pt-2 border-t border-border">
      {hasIntervention && (
        <div className="flex flex-wrap gap-2">
          {!acknowledged && (
            <Button
              type="button"
              variant="primary"
              size="lg"
              leftIcon={<CheckCircle2 className="w-4 h-4" />}
              onClick={onAcknowledge}
            >
              {t('controls.acknowledge')}
            </Button>
          )}
          <Button
            type="button"
            variant="outline"
            size="lg"
            leftIcon={<RotateCcw className="w-4 h-4" />}
            onClick={onRepeat}
          >
            {t('controls.repeat')}
          </Button>
          {isPlaying && (
            <Button
              type="button"
              variant="outline"
              size="lg"
              leftIcon={<VolumeX className="w-4 h-4" />}
              onClick={onStopWarning}
            >
              {t('controls.stopPlayback')}
            </Button>
          )}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
        <Button
          type="button"
          variant="ghost"
          size="sm"
          leftIcon={spokenEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
          onClick={() => {
            onToggleSpoken(!spokenEnabled);
          }}
        >
          {spokenEnabled ? t('controls.disableSpoken') : t('controls.enableSpoken')}
        </Button>

        <div className="flex items-center gap-3">
          <label htmlFor="warning-volume" className="text-xs text-text-secondary">
            {t('controls.volume')}
          </label>
          <input
            id="warning-volume"
            type="range"
            min={0.2}
            max={1}
            step={0.1}
            value={volume}
            onChange={(e) => {
              onVolumeChange(Number(e.target.value));
            }}
            className="w-24 accent-primary"
          />

          <label htmlFor="warning-locale" className="sr-only">
            {t('controls.warningLanguage')}
          </label>
          <select
            id="warning-locale"
            value={warningLocale}
            onChange={(e) => {
              onLocaleChange(e.target.value);
            }}
            className="rounded-md border border-border bg-surface px-2 py-1 text-xs text-text-primary"
          >
            {WARNING_LOCALES.map((loc) => (
              <option key={loc.value} value={loc.value}>
                {loc.label}
              </option>
            ))}
          </select>
        </div>
      </div>
    </div>
  );
}
