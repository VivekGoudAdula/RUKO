import type { ReactElement } from 'react';
import { PhoneIncoming, PhoneOff, Shield, ShieldCheck } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { unlockWarningAudio } from '@/features/interrupt/services/warningAudioService';
import { useCall } from '../context/CallContext';

/**
 * Elder-friendly global incoming-call screening dialog triggered by live WebSocket events.
 */
export function IncomingCallOverlay(): ReactElement | null {
  const { t } = useTranslation('communication');
  const {
    incomingCall,
    consentRequiredForCall,
    error,
    answerCall,
    grantConsentAndAnswer,
    declineCall,
  } = useCall();

  if (!incomingCall) return null;

  const screeningBadge = (() => {
    if (incomingCall.screening_status === 'familiar_contact') {
      return (
        <Badge variant="primary" icon={<ShieldCheck className="w-3.5 h-3.5" />}>
          {t('screening.familiarContact', {
            name: incomingCall.matched_contact_name ?? '',
            relationship: incomingCall.matched_contact_relationship ?? '',
          })}
        </Badge>
      );
    }
    if (incomingCall.screening_status === 'unrecognized_caller') {
      return <Badge variant="warning">{t('screening.unrecognizedCaller')}</Badge>;
    }
    return <Badge variant="neutral">{t('screening.unavailable')}</Badge>;
  })();

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="incoming-call-heading"
      className="fixed inset-0 z-50 flex items-center justify-center bg-text-primary/45 p-4 backdrop-blur-[2px]"
    >
      <div className="w-full max-w-lg rounded-2xl border-2 border-primary bg-surface p-6 shadow-xl space-y-5">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <p className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary-strong">
              <PhoneIncoming className="w-4 h-4" aria-hidden="true" />
              <span>{t('incoming.eyebrow')}</span>
            </p>
            <h2
              id="incoming-call-heading"
              className="font-display text-2xl font-bold text-text-primary"
            >
              {incomingCall.caller_display_name}
            </h2>
            <p className="text-sm text-text-secondary">
              {t('incoming.accountLabel')}: @{incomingCall.caller_username}
            </p>
          </div>
          {screeningBadge}
        </div>

        {incomingCall.caller_phone_last_four && (
          <p className="text-sm text-text-secondary rounded-md bg-surface-muted px-3 py-2">
            {t('incoming.unverifiedPhone', { lastFour: incomingCall.caller_phone_last_four })}
          </p>
        )}

        <Alert variant="info" title={t('incoming.screeningNoticeTitle')}>
          {t('incoming.screeningNoticeBody')}
        </Alert>

        {error && !consentRequiredForCall && (
          <Alert variant="danger" role="alert">
            {error}
          </Alert>
        )}

        {consentRequiredForCall && (
          <Alert variant="warning" title={t('incoming.consentPromptTitle')}>
            <div className="space-y-3">
              <p>{t('incoming.consentPromptBody')}</p>
              <Button
                type="button"
                size="lg"
                fullWidth
                onClick={() => {
                  void unlockWarningAudio();
                  void grantConsentAndAnswer();
                }}
              >
                {t('incoming.grantConsentAndAnswer')}
              </Button>
            </div>
          </Alert>
        )}

        <div className="space-y-3">
          <Button
            type="button"
            size="elder"
            fullWidth
            leftIcon={<Shield className="w-5 h-5" />}
            onClick={() => {
              void unlockWarningAudio();
              void answerCall(true);
            }}
          >
            {t('incoming.actions.answerWithRuko')}
          </Button>

          <Button
            type="button"
            variant="outline"
            size="lg"
            fullWidth
            onClick={() => {
              void answerCall(false);
            }}
          >
            {t('incoming.actions.answerWithoutProtection')}
          </Button>

          <Button
            type="button"
            variant="destructive"
            size="lg"
            fullWidth
            leftIcon={<PhoneOff className="w-5 h-5" />}
            onClick={declineCall}
          >
            {t('incoming.actions.decline')}
          </Button>
        </div>
      </div>
    </div>
  );
}
