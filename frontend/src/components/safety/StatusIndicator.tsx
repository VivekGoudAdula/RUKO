import type { ReactElement } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  Settings,
  XCircle,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import type { CapabilityStatus } from '@/types/api';

export interface StatusIndicatorProps {
  status: CapabilityStatus;
  labelOverride?: string;
}

const STATUS_META: Record<
  CapabilityStatus,
  {
    defaultLabel: string;
    variant: 'success' | 'danger' | 'warning' | 'neutral' | 'info';
    icon: ReactElement;
  }
> = {
  available: {
    defaultLabel: 'Available',
    variant: 'success',
    icon: <CheckCircle2 className="w-3.5 h-3.5" />,
  },
  disabled: {
    defaultLabel: 'Round 3 (Disabled)',
    variant: 'neutral',
    icon: <Clock className="w-3.5 h-3.5" />,
  },
  unavailable: {
    defaultLabel: 'Unavailable',
    variant: 'danger',
    icon: <XCircle className="w-3.5 h-3.5" />,
  },
  not_configured: {
    defaultLabel: 'Not configured',
    variant: 'warning',
    icon: <Settings className="w-3.5 h-3.5" />,
  },
  not_implemented: {
    defaultLabel: 'Not implemented',
    variant: 'neutral',
    icon: <Clock className="w-3.5 h-3.5" />,
  },
  initializing: {
    defaultLabel: 'Initializing',
    variant: 'info',
    icon: <Loader2 className="w-3.5 h-3.5" />,
  },
  degraded: {
    defaultLabel: 'Degraded',
    variant: 'warning',
    icon: <AlertTriangle className="w-3.5 h-3.5" />,
  },
};

/**
 * Displays a backend capability status using the shared CapabilityStatus contract.
 */
export function StatusIndicator({
  status,
  labelOverride,
}: StatusIndicatorProps): ReactElement {
  const meta = STATUS_META[status];
  const label = labelOverride ?? meta.defaultLabel;

  return (
    <Badge variant={meta.variant} icon={meta.icon} aria-label={`Status: ${label}`}>
      {label}
    </Badge>
  );
}
