import type { ReactElement, ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Spinner } from '@/components/ui/Spinner';
import { useAuth } from '@/features/auth/context/AuthContext';
import type { UserRole } from '@/types/api';

interface ProtectedRouteProps {
  children: ReactNode;
  requiredRole?: UserRole;
}

/**
 * Route guard that enforces server-verified authentication and optional role match.
 */
export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps): ReactElement {
  const { user, loading } = useAuth();
  const location = useLocation();
  const { t } = useTranslation('common');

  if (loading) {
    return (
      <div
        role="status"
        className="min-h-screen flex flex-col items-center justify-center gap-3 bg-background text-text-secondary"
      >
        <Spinner size="lg" />
        <span>{t('loading', { defaultValue: 'Loading…' })}</span>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (requiredRole && user.role !== requiredRole) {
    const fallback = user.role === 'guardian' ? '/guardian' : '/protect';
    return <Navigate to={fallback} replace />;
  }

  return <>{children}</>;
}
