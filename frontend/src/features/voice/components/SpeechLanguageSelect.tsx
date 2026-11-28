import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Select } from '@/components/ui/Select';
import type { SpeechLanguage } from '../types/voice';

export interface SpeechLanguageSelectProps {
  id?: string;
  value: SpeechLanguage;
  onChange: (lang: SpeechLanguage) => void;
  disabled?: boolean;
}

const SPEECH_LANGUAGE_OPTIONS: { value: SpeechLanguage; label: string }[] = [
  { value: 'auto', label: 'Auto-detect (Multilingual)' },
  { value: 'en', label: 'English' },
  { value: 'hi', label: 'हिंदी (Hindi)' },
  { value: 'te', label: 'తెలుగు (Telugu)' },
  { value: 'ta', label: 'தமிழ் (Tamil)' },
  { value: 'bn', label: 'বাংলা (Bengali)' },
];

/**
 * Independent speech-recognition language selector (separate from UI locale).
 */
export function SpeechLanguageSelect({
  id = 'speech-language-select',
  value,
  onChange,
  disabled = false,
}: SpeechLanguageSelectProps): ReactElement {
  const { t } = useTranslation('voice');

  return (
    <Select
      id={id}
      label={t('language.label')}
      description={t('language.description')}
      value={value}
      disabled={disabled}
      options={SPEECH_LANGUAGE_OPTIONS}
      onChange={(e) => {
        onChange(e.target.value as SpeechLanguage);
      }}
    />
  );
}
