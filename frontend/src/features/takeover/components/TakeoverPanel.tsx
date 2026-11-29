import type { ReactElement } from 'react';
import { Bot, MicOff, PhoneOff, Square } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import type { TakeoverScope, TakeoverState } from '../types/takeover';
import { TakeoverAuthorizationDialog } from './TakeoverAuthorizationDialog';

export interface TakeoverPanelProps {
  eligible: boolean;
  highRiskActive: boolean;
  state: TakeoverState;
  dialogOpen: boolean;
  activeSpokenText: string | null;
  micIsolated: boolean;
  trackReplaced: boolean;
  remainingSeconds: number;
  error: string | null;
  onOpenDialog: () => void;
  onCloseDialog: () => void;
  onAuthorize: (scope: TakeoverScope) => void;
  onCancelTakeover: () => void;
  onEndCall: () => void;
}

/**
 * Elder-controlled WebRTC voice takeover panel on /call/:callId.
 * Never activates automatically without explicit elder authorization.
 */
export function TakeoverPanel({
  eligible,
  highRiskActive,
  state,
  dialogOpen,
  activeSpokenText,
  micIsolated,
  trackReplaced,
  remainingSeconds,
  error,
  onOpenDialog,
  onCloseDialog,
  onAuthorize,
  onCancelTakeover,
  onEndCall,
}: TakeoverPanelProps): ReactElement {
  const { t } = useTranslation('takeover');
  const isRunning =
    state === 'preparing' ||
    state === 'active' ||
    state === 'speaking' ||
    state === 'disengaging';

  return (
    <Card className={highRiskActive ? 'border-primary-border' : undefined}>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle as="h2" className="flex items-center gap-2">
            <Bot className="w-5 h-5 text-primary" aria-hidden="true" />
            <span>{t('panel.title')}</span>
          </CardTitle>
          <Badge variant={trackReplaced ? 'primary' : 'neutral'}>
            {t(`states.${state}`)}
          </Badge>
        </div>
        <CardDescription>{t('panel.subtitle')}</CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {error && (
          <Alert variant="danger" role="alert">
            {error}
          </Alert>
        )}

        {micIsolated && (
          <Alert variant="info" title={t('panel.micIsolatedTitle')}>
            <div className="flex items-center gap-2">
              <MicOff className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>
                {t('panel.micIsolatedBody', { seconds: remainingSeconds })}
              </span>
            </div>
          </Alert>
        )}

        {activeSpokenText && isRunning && (
          <div className="rounded-lg border border-border bg-surface-muted p-3 text-sm">
            <p className="text-xs font-medium text-text-secondary mb-1">
              {t('panel.assistantSaying')}
            </p>
            <p className="text-text-primary">&ldquo;{activeSpokenText}&rdquo;</p>
          </div>
        )}

        <TakeoverAuthorizationDialog
          open={dialogOpen}
          onConfirm={onAuthorize}
          onCancel={onCloseDialog}
        />

        {!isRunning && !dialogOpen && (
          <Button
            type="button"
            variant={highRiskActive ? 'primary' : 'outline'}
            size="elder"
            fullWidth
            disabled={!eligible}
            leftIcon={<Bot className="w-5 h-5" />}
            onClick={onOpenDialog}
          >
            {t('panel.ctaButton')}
          </Button>
        )}

        {isRunning && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Button
              type="button"
              variant="outline"
              size="elder"
              leftIcon={<Square className="w-5 h-5" />}
              onClick={onCancelTakeover}
            >
              {t('panel.stopAndRestore')}
            </Button>
            <Button
              type="button"
              variant="destructive"
              size="elder"
              leftIcon={<PhoneOff className="w-5 h-5" />}
              onClick={onEndCall}
            >
              {t('panel.endCallNow')}
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
