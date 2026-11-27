/**
 * RUKO Frontend — Backend status badge component.
 *
 * Displays the current backend connectivity state with an accessible label.
 * Provides a refresh button for explicit user-triggered retries.
 */

import type { ReactElement } from 'react';
import { RefreshCw } from 'lucide-react';

type BackendStatus = 'loading' | 'connected' | 'error';

interface BackendStatusBadgeProps {
  status: BackendStatus;
  onRefresh: () => void;
}

const STATUS_CONFIG: Record<
  BackendStatus,
  { label: string; color: string; dotColor: string }
> = {
  loading: {
    label: 'Connecting…',
    color: '#526471',
    dotColor: '#B45309',
  },
  connected: {
    label: 'Connected',
    color: '#15803D',
    dotColor: '#15803D',
  },
  error: {
    label: 'Unavailable',
    color: '#DC2626',
    dotColor: '#DC2626',
  },
};

export function BackendStatusBadge({
  status,
  onRefresh,
}: BackendStatusBadgeProps): ReactElement {
  const config = STATUS_CONFIG[status];

  return (
    <div className="flex items-center gap-2">
      <span
        className="inline-flex items-center gap-1.5 text-sm font-medium"
        style={{ color: config.color }}
        aria-live="polite"
        aria-label={`Backend status: ${config.label}`}
      >
        <span
          className="w-2 h-2 rounded-full"
          style={{ backgroundColor: config.dotColor }}
          aria-hidden="true"
        />
        {config.label}
      </span>

      <button
        onClick={onRefresh}
        disabled={status === 'loading'}
        className="p-1 rounded transition-opacity hover:opacity-70 disabled:opacity-40"
        style={{ color: '#526471' }}
        aria-label="Refresh backend status"
        title="Refresh"
      >
        <RefreshCw className="w-4 h-4" aria-hidden="true" />
      </button>
    </div>
  );
}
