import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { PhoneCall, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { fetchFamilyStatus, requestFamilySupport } from '../api/guardianApi';
import type { FamilyStatus, SafetyCheck } from '../types/guardian';
import { SafetyCheckDialog } from './SafetyCheckDialog';

export interface FamilySupportPanelProps {
  protectionSessionId: string | null;
  incomingGuardianEvent?: { type: string; payload: Record<string, unknown> } | null;
}

/**
 * Elder-facing family support status and "Contact my family" action
 * for /call/:callId and /protect/listen.
 */
export function FamilySupportPanel({
  protectionSessionId,
  incomingGuardianEvent,
}: FamilySupportPanelProps): ReactElement {
  const { t } = useTranslation('guardian');
  const [familyStatus, setFamilyStatus] = useState<FamilyStatus | null>(null);
  const [contactRequest, setContactRequest] = useState<string | null>(null);
  const [needsOneTimeConfirm, setNeedsOneTimeConfirm] = useState(false);
  const [requesting, setRequesting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!protectionSessionId) return;
    const res = await fetchFamilyStatus(protectionSessionId);
    if (res.ok) {
      setFamilyStatus(res.data);
    }
  }, [protectionSessionId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    if (!incomingGuardianEvent || !protectionSessionId) return;
    if (incomingGuardianEvent.type === 'guardian.contact.requested') {
      const name =
        typeof incomingGuardianEvent.payload.guardian_display_name === 'string'
          ? incomingGuardianEvent.payload.guardian_display_name
          : 'Family';
      setContactRequest(name);
    }
    void refresh();
  }, [incomingGuardianEvent, protectionSessionId, refresh]);

  const handleRequestFamily = async (confirmOneTime = false): Promise<void> => {
    if (!protectionSessionId) return;
    setRequesting(true);
    setError(null);
    const res = await requestFamilySupport(protectionSessionId, confirmOneTime);
    setRequesting(false);
    if (res.ok) {
      setFamilyStatus(res.data);
      setNeedsOneTimeConfirm(false);
    } else if (res.status === 403 && !confirmOneTime) {
      setNeedsOneTimeConfirm(true);
    } else {
      setError(res.error);
    }
  };

  const handleSafetyResponded = (updated: SafetyCheck): void => {
    setFamilyStatus((prev) =>
      prev
        ? {
            ...prev,
            active_safety_check: updated,
            status:
              updated.state === 'elder_responded_safe' ||
              updated.state === 'elder_responded_need_help' ||
              updated.state === 'elder_responded_unsure'
                ? updated.state
                : prev.status,
          }
        : prev,
    );
  };

  const statusKey = familyStatus?.status ?? 'standby';

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle as="h2" className="flex items-center gap-2">
            <Users className="w-5 h-5 text-primary" aria-hidden="true" />
            <span>{t('elderPanel.title')}</span>
          </CardTitle>
          <Badge
            variant={
              statusKey === 'alert_acknowledged' || statusKey === 'elder_responded_safe'
                ? 'success'
                : statusKey === 'elder_responded_need_help' || statusKey === 'safety_check_requested'
                  ? 'warning'
                  : 'neutral'
            }
          >
            {t(`elderPanel.states.${statusKey}`, {
              name: familyStatus?.acknowledged_by_name ?? '',
            })}
          </Badge>
        </div>
        <CardDescription>{t('elderPanel.subtitle')}</CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {contactRequest && (
          <Alert variant="info" title={t('elderPanel.contactRequestedTitle')}>
            <div className="flex items-center gap-2">
              <PhoneCall className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>{t('elderPanel.contactRequestedBody', { name: contactRequest })}</span>
            </div>
          </Alert>
        )}

        {familyStatus?.active_safety_check && (
          <SafetyCheckDialog
            safetyCheck={familyStatus.active_safety_check}
            onResponded={handleSafetyResponded}
          />
        )}

        {error && (
          <Alert variant="danger" role="alert">
            {error}
          </Alert>
        )}

        {needsOneTimeConfirm && (
          <Alert variant="warning" title={t('elderPanel.oneTimeShareTitle')}>
            <div className="space-y-2">
              <p>{t('elderPanel.oneTimeShareBody')}</p>
              <Button
                type="button"
                size="lg"
                disabled={requesting}
                onClick={() => {
                  void handleRequestFamily(true);
                }}
              >
                {t('elderPanel.confirmOneTimeButton')}
              </Button>
            </div>
          </Alert>
        )}

        <Button
          type="button"
          variant="outline"
          size="elder"
          fullWidth
          disabled={
            !protectionSessionId ||
            requesting ||
            familyStatus?.status === 'no_authorized_guardian'
          }
          leftIcon={<Users className="w-5 h-5" />}
          onClick={() => {
            void handleRequestFamily(false);
          }}
        >
          {t('elderPanel.contactFamilyButton')}
        </Button>
      </CardContent>
    </Card>
  );
}
