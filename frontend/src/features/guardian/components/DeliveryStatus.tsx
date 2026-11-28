import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/Badge';
import type { DeliveryState } from '../types/guardian';

export interface DeliveryStatusProps {
  state: DeliveryState;
}

const VARIANT_MAP: Record<DeliveryState, 'neutral' | 'primary' | 'success' | 'warning' | 'danger'> = {
  pending: 'warning',
  sent: 'primary',
  delivered: 'primary',
  acknowledged: 'success',
  expired: 'neutral',
  cancelled: 'neutral',
  failed: 'danger',
};

export function DeliveryStatus({ state }: DeliveryStatusProps): ReactElement {
  const { t } = useTranslation('guardian');
  return <Badge variant={VARIANT_MAP[state]}>{t(`delivery.${state}`)}</Badge>;
}
