import { useState, type ReactElement } from 'react';
import { Bot, PhoneOff, Shield } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import type { TakeoverScope } from '../types/takeover';

export interface TakeoverAuthorizationDialogProps {
  open: boolean;
  onConfirm: (scope: TakeoverScope) => void;
  onCancel: () => void;
}

/**
 * Explicit elder authorization dialog explaining what Ruko Takeover does
 * and keeping speak-only vs speak-and-end-call permissions distinct.
 */
export function TakeoverAuthorizationDialog({
  open,
  onConfirm,
  onCancel,
}: TakeoverAuthorizationDialogProps): ReactElement | null {
  const { t } = useTranslation('takeover');
  const [selectedScope, setSelectedScope] = useState<TakeoverScope>('speak_only');

  if (!open) {
    return null;
  }

  return (
    <Card className="border-2 border-primary bg-primary-soft/50">
      <CardHeader>
        <CardTitle as="h3" className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-primary" aria-hidden="true" />
          <span>{t('dialog.title')}</span>
        </CardTitle>
        <CardDescription>{t('dialog.subtitle')}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <ul className="list-disc list-inside space-y-1 text-sm text-text-primary">
          <li>{t('dialog.points.replaceMic')}</li>
          <li>{t('dialog.points.identifyAssistant')}</li>
          <li>{t('dialog.points.refuseRequests')}</li>
          <li>{t('dialog.points.cancelAnytime')}</li>
        </ul>

        <div className="space-y-2">
          <label className="flex items-start gap-2.5 rounded-lg border border-border bg-surface p-3 cursor-pointer">
            <input
              type="radio"
              name="takeover-scope"
              checked={selectedScope === 'speak_only'}
              onChange={() => {
                setSelectedScope('speak_only');
              }}
              className="mt-1 accent-primary"
            />
            <span className="text-sm">
              <strong className="block text-text-primary">{t('dialog.speakOnlyTitle')}</strong>
              <span className="text-text-secondary">{t('dialog.speakOnlyBody')}</span>
            </span>
          </label>

          <label className="flex items-start gap-2.5 rounded-lg border border-border bg-surface p-3 cursor-pointer">
            <input
              type="radio"
              name="takeover-scope"
              checked={selectedScope === 'speak_and_end_call'}
              onChange={() => {
                setSelectedScope('speak_and_end_call');
              }}
              className="mt-1 accent-primary"
            />
            <span className="text-sm">
              <strong className="block text-text-primary flex items-center gap-1.5">
                <PhoneOff className="w-4 h-4 text-danger" aria-hidden="true" />
                <span>{t('dialog.speakAndEndTitle')}</span>
              </strong>
              <span className="text-text-secondary">{t('dialog.speakAndEndBody')}</span>
            </span>
          </label>
        </div>

        <div className="flex flex-wrap gap-3">
          <Button
            type="button"
            variant="primary"
            size="elder"
            leftIcon={<Shield className="w-5 h-5" />}
            onClick={() => {
              onConfirm(selectedScope);
            }}
          >
            {t('dialog.confirmButton')}
          </Button>
          <Button type="button" variant="outline" size="elder" onClick={onCancel}>
            {t('dialog.cancelButton')}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
