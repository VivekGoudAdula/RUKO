import { useEffect, useState, type ReactElement, type ReactNode } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Bell,
  FileText,
  Home,
  Link2,
  LogOut,
  Menu,
  Shield,
  SlidersHorizontal,
  UserCheck,
  UserCircle,
  Users,
  X,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { TFunction } from 'i18next';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { LanguageSelector } from '@/components/navigation/LanguageSelector';
import { SkipLink } from '@/components/navigation/SkipLink';
import { useAuth } from '@/features/auth/context/AuthContext';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';
import { cn } from '@/lib/cn';
import { ShellContext } from './ShellContext';

interface SidebarNavItem {
  id: string;
  label: string;
  to: string;
  icon: ReactNode;
  active: boolean;
}

interface SidebarSection {
  heading: string;
  items: SidebarNavItem[];
}

function buildElderSections(
  pathname: string,
  t: TFunction<'navigation'>,
  showFamily: boolean,
): SidebarSection[] {
  const mainItems: SidebarNavItem[] = [
    { id: 'overview', label: t('links.overview', { defaultValue: 'Overview' }), to: '/protect', icon: <Home className="w-4 h-4" />, active: pathname === '/protect' },
    { id: 'protection', label: t('links.protect', { defaultValue: 'Protection' }), to: '/protect/listen', icon: <Shield className="w-4 h-4" />, active: pathname === '/protect/listen' || pathname.startsWith('/protect/sessions') || pathname.startsWith('/call/') },
    ...(showFamily
      ? [{ id: 'family', label: t('links.myFamily', { defaultValue: 'My family' }), to: '/protect/family', icon: <Users className="w-4 h-4" />, active: pathname === '/protect/family' }]
      : []),
    { id: 'contacts', label: t('links.trustedContacts', { defaultValue: 'Trusted contacts' }), to: '/protect/contacts', icon: <UserCheck className="w-4 h-4" />, active: pathname === '/protect/contacts' },
    { id: 'incidents', label: t('links.incidentReports', { defaultValue: 'Incident reports' }), to: '/protect/incidents', icon: <FileText className="w-4 h-4" />, active: pathname.startsWith('/protect/incidents') },
  ];

  return [
    {
      heading: 'Main',
      items: mainItems,
    },
    {
      heading: 'Settings',
      items: [
        { id: 'profile', label: t('links.profile', { defaultValue: 'Profile' }), to: '/settings/profile', icon: <UserCircle className="w-4 h-4" />, active: pathname === '/settings/profile' },
        { id: 'privacy', label: t('links.privacy', { defaultValue: 'Privacy & consent' }), to: '/settings/privacy', icon: <Shield className="w-4 h-4" />, active: pathname === '/settings/privacy' },
        { id: 'accessibility', label: t('links.accessibility', { defaultValue: 'Accessibility' }), to: '/settings/accessibility', icon: <SlidersHorizontal className="w-4 h-4" />, active: pathname === '/settings/accessibility' },
      ],
    },
  ];
}

function buildGuardianSections(
  pathname: string,
  hash: string,
  t: TFunction<'navigation'>,
  guardianEnabled: boolean,
): SidebarSection[] {
  const onDashboard = pathname === '/guardian';
  const mainItems: SidebarNavItem[] = guardianEnabled
    ? [
        { id: 'overview', label: t('links.guardianOverview', { defaultValue: 'Overview' }), to: '/guardian', icon: <Home className="w-4 h-4" />, active: onDashboard && !hash },
        { id: 'family', label: 'Connected family', to: '/guardian#family', icon: <Users className="w-4 h-4" />, active: onDashboard && hash === '#family' },
        { id: 'alerts', label: 'Safety alerts', to: '/guardian#alerts', icon: <Bell className="w-4 h-4" />, active: pathname.startsWith('/guardian/alerts') || (onDashboard && hash === '#alerts') },
        { id: 'connect', label: t('links.guardianConnect', { defaultValue: 'Connect with elder' }), to: '/guardian/connect', icon: <Link2 className="w-4 h-4" />, active: pathname === '/guardian/connect' },
      ]
    : [
        { id: 'overview', label: t('links.guardianOverview', { defaultValue: 'Overview' }), to: '/guardian', icon: <Home className="w-4 h-4" />, active: onDashboard },
      ];

  return [
    {
      heading: 'Main',
      items: mainItems,
    },
    {
      heading: 'Settings',
      items: [
        { id: 'profile', label: t('links.profile', { defaultValue: 'Profile' }), to: '/settings/profile', icon: <UserCircle className="w-4 h-4" />, active: pathname === '/settings/profile' },
        { id: 'privacy', label: t('links.privacy', { defaultValue: 'Privacy & consent' }), to: '/settings/privacy', icon: <Shield className="w-4 h-4" />, active: pathname === '/settings/privacy' },
        { id: 'accessibility', label: t('links.accessibility', { defaultValue: 'Accessibility' }), to: '/settings/accessibility', icon: <SlidersHorizontal className="w-4 h-4" />, active: pathname === '/settings/accessibility' },
      ],
    },
  ];
}

export function AuthenticatedShell({ children }: { children?: ReactNode }): ReactElement {
  const { user, logout } = useAuth();
  const { features } = useProductFeatures();
  const { pathname, hash } = useLocation();
  const navigate = useNavigate();
  const { t } = useTranslation('navigation');
  const [drawerOpen, setDrawerOpen] = useState(false);

  const isGuardian = user?.role === 'guardian';
  const consoleHome = isGuardian ? '/guardian' : '/protect';
  const consoleLabel = isGuardian
    ? t('guardianConsoleHeading', { defaultValue: 'Guardian Console' })
    : 'Protection Console';
  const sections = isGuardian
    ? buildGuardianSections(pathname, hash, t, features.guardianDashboard)
    : buildElderSections(pathname, t, features.guardianPairing);

  useEffect(() => {
    setDrawerOpen(false);
  }, [pathname, hash]);

  useEffect(() => {
    if (!drawerOpen) return;
    const onKeyDown = (e: KeyboardEvent): void => {
      if (e.key === 'Escape') setDrawerOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [drawerOpen]);

  const handleLogout = async (): Promise<void> => {
    await logout();
    navigate('/', { replace: true });
  };

  const sidebarContent = (
    <div className="flex flex-col h-full justify-between">
      <div className="space-y-6">
        <div className="px-2 pt-1 space-y-2">
          <Link to={consoleHome} className="inline-flex items-center min-h-[44px]" aria-label="RUKO Console Home">
            <RukoLogo size="sm" />
          </Link>
          <p className="text-xs font-semibold uppercase tracking-wider text-primary-strong">
            {consoleLabel}
          </p>
        </div>

        <nav aria-label={consoleLabel} className="space-y-5">
          {sections.map((section) => (
            <div key={section.heading} className="space-y-1">
              <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                {section.heading}
              </p>
              <ul className="space-y-0.5">
                {section.items.map((item) => (
                  <li key={item.id}>
                    <Link
                      to={item.to}
                      aria-current={item.active ? 'page' : undefined}
                      className={cn(
                        'min-h-[44px] flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                        item.active
                          ? 'bg-primary-soft text-primary-strong font-semibold'
                          : 'text-text-secondary hover:bg-surface-muted hover:text-text-primary',
                      )}
                    >
                      <span aria-hidden="true">{item.icon}</span>
                      <span>{item.label}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
      </div>

      <div className="pt-4 mt-6 border-t border-border space-y-3">
        <div className="px-1">
          <LanguageSelector id="sidebar-lang" compact />
        </div>

        <button
          type="button"
          onClick={() => {
            void handleLogout();
          }}
          className="w-full min-h-[44px] flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium text-text-secondary hover:bg-surface-muted hover:text-text-primary transition-colors cursor-pointer"
        >
          <LogOut className="w-4 h-4" aria-hidden="true" />
          <span>{t('links.logout', { defaultValue: 'Sign out' })}</span>
        </button>

        {user && (
          <div className="px-2 py-2 rounded-lg bg-surface-muted/60">
            <p className="text-sm font-semibold text-text-primary truncate">{user.display_name}</p>
            <p className="text-xs text-text-secondary truncate">
              @{user.username} &middot; {user.role}
            </p>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <ShellContext.Provider value={true}>
      <div className="min-h-screen bg-background text-text-primary flex flex-col md:flex-row">
        <SkipLink targetId="main-content" />

        {/* Mobile drawer */}
        {drawerOpen && (
          <div className="md:hidden fixed inset-0 z-40 flex">
            <div
              className="fixed inset-0 bg-text-primary/30"
              aria-hidden="true"
              onClick={() => {
                setDrawerOpen(false);
              }}
            />
            <aside
              id="mobile-role-sidebar"
              className="relative z-50 w-64 max-w-[85vw] h-full overflow-y-auto border-r border-border bg-surface p-4"
            >
              {sidebarContent}
            </aside>
          </div>
        )}

        {/* Persistent desktop sidebar */}
        <aside className="hidden md:flex md:w-64 md:shrink-0 md:flex-col md:sticky md:top-0 md:h-screen md:overflow-y-auto border-r border-border bg-surface p-4">
          {sidebarContent}
        </aside>

        {/* Main column with top console bar + content outlet */}
        <div className="flex-1 min-w-0 flex flex-col">
          <header className="sticky top-0 z-30 border-b border-border bg-surface px-4 sm:px-6 h-14 flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label={drawerOpen ? 'Close navigation menu' : 'Open navigation menu'}
                aria-expanded={drawerOpen}
                aria-controls="mobile-role-sidebar"
                onClick={() => {
                  setDrawerOpen((prev) => !prev);
                }}
                className="md:hidden min-h-[40px] min-w-[40px] inline-flex items-center justify-center rounded-lg border border-border bg-surface text-text-primary hover:bg-surface-muted cursor-pointer"
              >
                {drawerOpen ? <X className="w-5 h-5" aria-hidden="true" /> : <Menu className="w-5 h-5" aria-hidden="true" />}
              </button>
              <span className="text-sm font-semibold text-primary-strong">{consoleLabel}</span>
            </div>

            <div className="flex items-center gap-2">
              <Link
                to="/settings/profile"
                className="min-h-[40px] inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-3 py-1.5 text-sm font-medium text-text-primary hover:bg-surface-muted"
              >
                <UserCircle className="w-4 h-4" aria-hidden="true" />
                <span>{t('links.profile', { defaultValue: 'Profile' })}</span>
              </Link>
            </div>
          </header>

          <main id="main-content" tabIndex={-1} className="flex-1 min-w-0 focus:outline-none">
            {children ?? <Outlet />}
          </main>
        </div>
      </div>
    </ShellContext.Provider>
  );
}
