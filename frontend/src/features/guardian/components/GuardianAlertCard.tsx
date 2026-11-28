import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, ChevronRight, ShieldAlert } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import type { GuardianAlert } from '../types/guardian';
import { DeliveryStatus } from './DeliveryStatus';

export interface GuardianAlertCardProps {
  alert: GuardianAlert;
  onAcknowledge?: (alertId: string) => void;
}

export function GuardianAlertCard({ alert, onAcknowledge }: GuardianAlertCardProps): ReactElement {
  const { t } = useTranslation('guardian');
  const isUnackedHigh = alert.severity === 'high' && alert.delivery_state !== 'acknowledged';

  return (
    <div
      className={`rounded-lg border p-4 space-y-3 ${
        isUnackedHigh ? 'border-danger bg-danger-soft/40' : 'border-border bg-surface'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldAlert
            className={`w-5 h-5 ${alert.severity === 'high' ? 'text-danger' : 'text-warning'}`}
            aria-hidden="true"
          />
          <span className="font-semibold text-text-primary">{alert.elder_display_name}</span>
          <Badge variant={alert.severity === 'high' ? 'danger' : 'warning'}>
            {t(`severity.${alert.severity}`, { defaultValue: alert.severity })}
          </Badge>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <DeliveryStatus state={alert.delivery_state} />
          <span className="text-xs text-text-secondary">
            {new Date(alert.created_at).toLocaleTimeString()}
          </span>
        </div>
      </div>

      <p className="text-sm text-text-primary">{alert.summary}</p>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs text-text-secondary">
          {t('alerts.categoryLabel')}: {alert.suspected_category.replace(/_/g, ' ')}
        </span>
        <div className="flex flex-wrap gap-2">
          {onAcknowledge && alert.delivery_state !== 'acknowledged' && (
            <Button
              type="button"
              size="sm"
              variant="primary"
              leftIcon={<CheckCircle2 className="w-4 h-4" />}
              onClick={() => {
                onAcknowledge(alert.alert_id);
              }}
            >
              {t('actions.acknowledge')}
            </Button>
          )}
          <Link
            to={`/guardian/alerts/${alert.alert_id}`}
            className="inline-flex items-center gap-1 rounded-md border border-border px-3 py-1.5 text-sm font-medium text-text-primary hover:bg-surface-muted"
          >
            <span>{t('actions.viewDetails')}</span>
            <ChevronRight className="w-4 h-4" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </div>
  );
}
