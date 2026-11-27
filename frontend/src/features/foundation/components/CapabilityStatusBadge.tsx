/**
 * RUKO Frontend — Capability status badge.
 *
 * Visual indicator for a single capability's operational status.
 * Uses both colour and text — never colour alone.
 */

import type { ReactElement } from 'react';
import type { CapabilityStatus } from '@/types/api';

interface CapabilityStatusBadgeProps {
  status: CapabilityStatus;
}

const STATUS_DISPLAY: Record<CapabilityStatus, { label: string; color: string; bg: string }> = {
  available: { label: 'Available', color: '#15803D', bg: '#F0FDF4' },
  unavailable: { label: 'Unavailable', color: '#DC2626', bg: '#FEF2F2' },
  not_configured: { label: 'Not configured', color: '#B45309', bg: '#FFFBEB' },
  not_implemented: { label: 'Not implemented', color: '#526471', bg: '#F1F5F9' },
  initializing: { label: 'Initializing', color: '#087F6D', bg: '#F0FDFA' },
  degraded: { label: 'Degraded', color: '#B45309', bg: '#FFFBEB' },
};

export function CapabilityStatusBadge({ status }: CapabilityStatusBadgeProps): ReactElement {
  const display = STATUS_DISPLAY[status];

  return (
    <span
      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium whitespace-nowrap"
      style={{ color: display.color, backgroundColor: display.bg }}
      aria-label={`Status: ${display.label}`}
    >
      {display.label}
    </span>
  );
}
