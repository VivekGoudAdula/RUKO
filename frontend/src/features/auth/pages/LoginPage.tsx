import { useState, type FormEvent, type ReactElement } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, ShieldCheck } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/features/auth/context/AuthContext';

/**
 * Sign-in page backed by HttpOnly cookie authentication.
 */
export function LoginPage(): ReactElement {
  const { t } = useTranslation('auth');
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const fromPath = (location.state as { from?: string } | null)?.from;

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    const target = user.role === 'guardian' ? '/guardian' : '/protect';
    return <Navigate to={target} replace />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    const result = await login({ username: username.trim(), password });
    setSubmitting(false);

    if (!result.ok) {
      setError(result.error);
      return;
    }

    const defaultRoute = result.data.role === 'guardian' ? '/guardian' : '/protect';
    const nextRoute =
      fromPath && fromPath.startsWith('/') && fromPath !== '/login' ? fromPath : defaultRoute;
    navigate(nextRoute, { replace: true });
  };

  return (
    <PublicLayout hideFooter logoOnlyHeader centerMain>
      <PageContainer size="narrow" className="max-w-md px-0">
        <Card>
          <CardHeader>
            <div className="inline-flex items-center gap-2 text-primary-strong text-sm font-semibold mb-1">
              <ShieldCheck className="w-4 h-4" aria-hidden="true" />
              <span>{t('login.eyebrow')}</span>
            </div>
            <h1 className="text-2xl font-display font-bold leading-none tracking-tight text-text-primary">
              {t('login.title')}
            </h1>
            <CardDescription>{t('login.subtitle')}</CardDescription>
          </CardHeader>

          <CardContent>
            <form
              onSubmit={(e) => {
                void handleSubmit(e);
              }}
              className="space-y-5"
              noValidate
            >
              {error && (
                <Alert variant="danger" role="alert" title={t('login.errorTitle')}>
                  {error}
                </Alert>
              )}

              <Input
                id="login-username"
                name="username"
                label={t('fields.username.label')}
                description={t('fields.username.hint')}
                autoComplete="username"
                required
                value={username}
                onChange={(e) => {
                  setUsername(e.target.value);
                }}
              />

              <div className="space-y-1.5">
                <Input
                  id="login-password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  label={t('fields.password.label')}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                  }}
                />
                <button
                  type="button"
                  onClick={() => {
                    setShowPassword((prev) => !prev);
                  }}
                  className="min-h-[44px] inline-flex items-center gap-1.5 text-sm font-medium text-primary-strong hover:underline cursor-pointer"
                >
                  {showPassword ? (
                    <EyeOff className="w-4 h-4" aria-hidden="true" />
                  ) : (
                    <Eye className="w-4 h-4" aria-hidden="true" />
                  )}
                  <span>
                    {showPassword ? t('fields.password.hide') : t('fields.password.show')}
                  </span>
                </button>
              </div>

              <Button type="submit" size="lg" fullWidth loading={submitting}>
                {t('login.submit')}
              </Button>
            </form>

            <p className="mt-6 text-sm text-text-secondary text-center">
              {t('login.noAccount')}{' '}
              <Link to="/register" className="font-semibold text-primary-strong hover:underline">
                {t('login.createAccountLink')}
              </Link>
            </p>
          </CardContent>
        </Card>
      </PageContainer>
    </PublicLayout>
  );
}
