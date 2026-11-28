import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { Bell, FileText, Home, Link2, Settings, ShieldCheck, Users } from 'lucide-react';
import { cn } from '@/lib/cn';

export interface GuardianNavItem {
  id: string;
  label: string;
  icon: ReactElement;
  to?: string;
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

export const GUARDIAN_LIVE_ITEMS = (
  pathname: string,
  labels: { overview: string; connect: string; privacy: string; profile: string },
): GuardianNavItem[] => [
  {
    id: 'overview',
    label: labels.overview,
    icon: <Home className="w-4 h-4" />,
    to: '/guardian',
    active: pathname === '/guardian',
  },
  {
    id: 'connect',
    label: labels.connect,
    icon: <Link2 className="w-4 h-4" />,
    to: '/guardian/connect',
    active: pathname === '/guardian/connect',
  },
  {
    id: 'privacy',
    label: labels.privacy,
    icon: <ShieldCheck className="w-4 h-4" />,
    to: '/settings/privacy',
    active: pathname === '/settings/privacy',
  },
  {
    id: 'profile',
    label: labels.profile,
    icon: <Settings className="w-4 h-4" />,
    to: '/settings/profile',
    active: pathname === '/settings/profile',
  },
];

export interface GuardianSidebarProps {
  items?: GuardianNavItem[] | undefined;
  heading?: string | undefined;
  className?: string | undefined;
}

/**
 * Reusable guardian navigation sidebar for live and preview views.
 */
export function GuardianSidebar({
  items = DEFAULT_ITEMS,
  heading = 'Guardian Console',
  className,
}: GuardianSidebarProps): ReactElement {
  return (
    <aside
      aria-label="Guardian navigation"
      className={cn('w-full md:w-64 shrink-0 rounded-lg border border-border bg-surface p-3', className)}
    >
      <p className="px-3 py-2 text-xs font-semibold uppercase tracking-wide text-text-muted">
        {heading}
      </p>
      <ul className="space-y-1">
        {items.map((item) => (
          <li key={item.id}>
            {item.to ? (
              <Link
                to={item.to}
                aria-current={item.active ? 'page' : undefined}
                className={cn(
                  'w-full min-h-[44px] flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                  item.active
                    ? 'bg-primary-soft text-primary-strong font-semibold'
                    : 'text-text-secondary hover:bg-surface-muted hover:text-text-primary',
                )}
              >
                <span aria-hidden="true">{item.icon}</span>
                <span>{item.label}</span>
              </Link>
            ) : (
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
            )}
          </li>
        ))}
      </ul>
    </aside>
  );
}
