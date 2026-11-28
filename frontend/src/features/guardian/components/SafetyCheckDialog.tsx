import { useState, type ReactElement } from 'react';
import { CheckCircle2, HelpCircle, ShieldAlert } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { respondToSafetyCheck } from '../api/guardianApi';
import type { SafetyCheck } from '../types/guardian';

export interface SafetyCheckDialogProps {
  safetyCheck: SafetyCheck;
  onResponded: (updated: SafetyCheck) => void;
}

/**
 * Elder-only accessible safety confirmation prompt.
 * Guardians cannot submit a safety confirmation on behalf of the elder.
 */
export function SafetyCheckDialog({
  safetyCheck,
  onResponded,
}: SafetyCheckDialogProps): ReactElement | null {
  const { t } = useTranslation('guardian');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (safetyCheck.state !== 'requested') {
    return null;
  }

  const handleChoice = async (choice: 'safe' | 'need_help' | 'unsure'): Promise<void> => {
    setSubmitting(true);
    setError(null);
    const res = await respondToSafetyCheck(safetyCheck.check_id, choice);
    setSubmitting(false);
    if (res.ok) {
      onResponded(res.data);
    } else {
      setError(res.error);
    }
  };

  return (
    <Card className="border-2 border-primary bg-primary-soft/50">
      <CardHeader>
        <CardTitle as="h3">{t('safetyCheck.promptTitle')}</CardTitle>
        <CardDescription>
          {t('safetyCheck.promptBody', { name: safetyCheck.requesting_guardian_name })}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {error && <p className="text-sm text-danger">{error}</p>}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <Button
            type="button"
            size="elder"
            variant="primary"
            disabled={submitting}
            leftIcon={<CheckCircle2 className="w-5 h-5" />}
            onClick={() => {
              void handleChoice('safe');
            }}
          >
            {t('safetyCheck.iAmSafe')}
          </Button>
          <Button
            type="button"
            size="elder"
            variant="destructive"
            disabled={submitting}
            leftIcon={<ShieldAlert className="w-5 h-5" />}
            onClick={() => {
              void handleChoice('need_help');
            }}
          >
            {t('safetyCheck.iNeedHelp')}
          </Button>
          <Button
            type="button"
            size="elder"
            variant="outline"
            disabled={submitting}
            leftIcon={<HelpCircle className="w-5 h-5" />}
            onClick={() => {
              void handleChoice('unsure');
            }}
          >
            {t('safetyCheck.iAmUnsure')}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
