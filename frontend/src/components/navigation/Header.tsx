import { useMemo, useRef, useState, type ReactElement } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, Menu } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ENABLE_UI_PREVIEW } from '@/config/appConfig';
import { cn } from '@/lib/cn';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { useAuth } from '@/features/auth/context/AuthContext';
import { LanguageSelector } from './LanguageSelector';
import { MobileMenu, type NavItem } from './MobileMenu';

/**
 * Responsive top navigation bar for the RUKO application.
 * Adapts links based on server-verified authentication state and role.
 */
export function Header(): ReactElement {
  const { t } = useTranslation('navigation');
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement>(null);

  const navItems = useMemo<NavItem[]>(() => {
    const items: NavItem[] = [
      { label: t('links.home'), to: '/', current: location.pathname === '/' },
    ];

    if (user) {
      if (user.role === 'elder') {
        items.push({
          label: t('links.protect'),
          to: '/protect',
          current: location.pathname.startsWith('/protect'),
        });
      } else {
        items.push({
          label: t('links.guardian'),
          to: '/guardian',
          current: location.pathname.startsWith('/guardian'),
        });
      }
      items.push({
        label: t('links.callerConsole'),
        to: '/caller',
        current: location.pathname === '/caller',
      });
      items.push({
        label: t('links.privacy'),
        to: '/settings/privacy',
        current: location.pathname === '/settings/privacy',
      });
      items.push({
        label: t('links.profile'),
        to: '/settings/profile',
        current: location.pathname === '/settings/profile',
      });
    } else {
      items.push(
        {
          label: t('links.login'),
          to: '/login',
          current: location.pathname === '/login',
        },
        {
          label: t('links.register'),
          to: '/register',
          current: location.pathname === '/register',
        },
      );
    }

    items.push(
      {
        label: t('links.accessibility'),
        to: '/settings/accessibility',
        current: location.pathname === '/settings/accessibility',
      },
      {
        label: t('links.system'),
        to: '/system',
        current: location.pathname === '/system',
      },
    );

    if (ENABLE_UI_PREVIEW && !user) {
      items.push({
        label: t('links.uiPreview'),
        to: '/ui-preview',
        current: location.pathname === '/ui-preview',
      });
    }
    return items;
  }, [t, location.pathname, user]);

  const handleLogout = async (): Promise<void> => {
    await logout();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-surface/95 backdrop-blur-sm">
      <div className="mx-auto max-w-[1280px] px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link
          to={user ? (user.role === 'elder' ? '/protect' : '/guardian') : '/'}
          aria-label="RUKO Home"
          className="inline-flex items-center min-h-[44px] rounded-md px-1"
        >
          <RukoLogo size="sm" />
        </Link>

        <nav aria-label={t('mainNavLabel')} className="hidden lg:flex items-center gap-1">
          {navItems.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              aria-current={item.current ? 'page' : undefined}
              className={cn(
                'min-h-[44px] inline-flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors whitespace-nowrap',
                item.current
                  ? 'bg-primary-soft text-primary-strong font-semibold'
                  : 'text-text-secondary hover:bg-surface-muted hover:text-text-primary',
              )}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <div className="hidden sm:block">
            <LanguageSelector id="desktop-language-select" compact />
          </div>

          {user && (
            <button
              type="button"
              onClick={() => {
                void handleLogout();
              }}
              className="hidden lg:inline-flex min-h-[44px] items-center gap-1.5 rounded-md border border-border bg-surface px-3 py-2 text-sm font-medium text-text-primary hover:bg-surface-muted cursor-pointer"
            >
              <LogOut className="w-4 h-4" aria-hidden="true" />
              <span>{t('links.logout')}</span>
            </button>
          )}

          <button
            ref={menuButtonRef}
            type="button"
            aria-label={t('menu.open')}
            aria-expanded={menuOpen}
            onClick={() => {
              setMenuOpen(true);
            }}
            className="lg:hidden inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-md border border-border bg-surface text-text-primary hover:bg-surface-muted"
          >
            <Menu className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>
      </div>

      <MobileMenu
        open={menuOpen}
        onClose={() => {
          setMenuOpen(false);
        }}
        items={navItems}
        returnFocusRef={menuButtonRef}
        onLogout={user ? () => void handleLogout() : undefined}
      />
    </header>
  );
}
