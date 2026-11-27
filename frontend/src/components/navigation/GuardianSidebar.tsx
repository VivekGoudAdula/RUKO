import type { ReactElement } from 'react';
import { Bell, FileText, Home, Settings, Users } from 'lucide-react';
import { cn } from '@/lib/cn';

export interface GuardianNavItem {
  id: string;
  label: string;
  icon: ReactElement;
  active?: boolean;
  plannedModule?: string;
}

const DEFAULT_ITEMS: GuardianNavItem[] = [
  { id: 'overview', label: 'Overview', icon: <Home className="w-4 h-4" />, active: true },
  { id: 'incidents', label: 'Active incidents', icon: <Bell className="w-4 h-4" />, plannedModule: 'Module 07' },
  { id: 'contacts', label: 'Trusted contacts', icon: <Users className="w-4 h-4" />, plannedModule: 'Module 02' },
  { id: 'reports', label: 'Incident reports', icon: <FileText className="w-4 h-4" />, plannedModule: 'Module 09' },
  { id: 'settings', label: 'Settings', icon: <Settings className="w-4 h-4" />, plannedModule: 'Module 02' },
];

export interface GuardianSidebarProps {
  items?: GuardianNavItem[];
  className?: string;
}

/**
 * Reusable guardian navigation sidebar for Modules 02/07/09.
 * In Module 01, non-implemented items render honestly as disabled preview items.
 */
export function GuardianSidebar({
  items = DEFAULT_ITEMS,
  className,
}: GuardianSidebarProps): ReactElement {
  return (
    <aside
      aria-label="Guardian navigation preview"
      className={cn('w-full md:w-64 shrink-0 rounded-lg border border-border bg-surface p-3', className)}
    >
      <p className="px-3 py-2 text-xs font-semibold uppercase tracking-wide text-text-muted">
        Guardian Console (Preview)
      </p>
      <ul className="space-y-1">
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              disabled={Boolean(item.plannedModule)}
              className={cn(
                'w-full min-h-[44px] flex items-center justify-between gap-2 rounded-md px-3 py-2 text-sm font-medium text-left',
                item.active
                  ? 'bg-primary-soft text-primary-strong'
                  : 'text-text-secondary',
                item.plannedModule && 'opacity-65 cursor-not-allowed',
              )}
            >
              <span className="flex items-center gap-2.5">
                <span aria-hidden="true">{item.icon}</span>
                <span>{item.label}</span>
              </span>
              {item.plannedModule && (
                <span className="text-[11px] text-text-muted">{item.plannedModule}</span>
              )}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
