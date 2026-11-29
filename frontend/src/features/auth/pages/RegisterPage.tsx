import { useState, type FormEvent, type ReactElement } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Shield, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useAuth } from '@/features/auth/context/AuthContext';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';
import { SUPPORTED_LANGUAGES } from '@/i18n/languageRegistry';
import { cn } from '@/lib/cn';
import type { UserRole } from '@/types/api';

const MIN_PASSPHRASE_LENGTH = 15;

/**
 * Account registration page with explicit Elder / Guardian role selection
 * and strong passphrase policy (>= 15 characters).
 */
export function RegisterPage(): ReactElement {
  const { t, i18n } = useTranslation('auth');
  const { user, register } = useAuth();
  const { features } = useProductFeatures();
  const navigate = useNavigate();

  const [role, setRole] = useState<UserRole>('elder');
  const [username, setUsername] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [preferredLocale, setPreferredLocale] = useState(i18n.language || 'en-IN');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to={user.role === 'guardian' ? '/guardian' : '/protect'} replace />;
  }

  const languageOptions = SUPPORTED_LANGUAGES.map((lang) => ({
    value: lang.locale,
    label: `${lang.nativeName} (${lang.englishName})`,
  }));

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);

    if (password.length < MIN_PASSPHRASE_LENGTH) {
      setError(t('register.passwordTooShort', { min: MIN_PASSPHRASE_LENGTH }));
      return;
    }

    setSubmitting(true);
    const result = await register({
      username: username.trim(),
      display_name: displayName.trim(),
      password,
      role,
      preferred_locale: preferredLocale,
    });
    setSubmitting(false);

    if (!result.ok) {
      setError(result.error);
      return;
    }

    navigate(result.data.role === 'guardian' ? '/guardian' : '/protect', { replace: true });
  };

  return (
    <PublicLayout hideFooter logoOnlyHeader centerMain>
      <PageContainer size="narrow" className="max-w-lg px-0">
        <Card>
          <CardHeader>
            <h1 className="text-2xl font-display font-bold leading-none tracking-tight text-text-primary">
              {t('register.title')}
            </h1>
            <CardDescription>{t('register.subtitle')}</CardDescription>
          </CardHeader>

          <CardContent>
            <form
              onSubmit={(e) => {
                void handleSubmit(e);
              }}
              className="space-y-6"
              noValidate
            >
              {error && (
                <Alert variant="danger" role="alert" title={t('register.errorTitle')}>
                  {error}
                </Alert>
              )}

              {features.guardianExperience && (
                <fieldset className="space-y-2.5">
                  <legend className="text-sm font-medium text-text-primary">
                    {t('register.rolePrompt')}
                  </legend>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <button
                      type="button"
                      aria-pressed={role === 'elder'}
                      onClick={() => {
                        setRole('elder');
                      }}
                      className={cn(
                        'min-h-[76px] rounded-lg border p-4 text-left transition-colors cursor-pointer space-y-1',
                        role === 'elder'
                          ? 'border-primary bg-primary-soft text-primary-strong'
                          : 'border-border bg-surface hover:bg-surface-muted',
                      )}
                    >
                      <div className="flex items-center gap-2 font-semibold text-base">
                        <Shield className="w-5 h-5 shrink-0" aria-hidden="true" />
                        <span>{t('register.roles.elder.title')}</span>
                      </div>
                      <p className="text-xs text-text-secondary">
                        {t('register.roles.elder.description')}
                      </p>
                    </button>

                    <button
                      type="button"
                      aria-pressed={role === 'guardian'}
                      onClick={() => {
                        setRole('guardian');
                      }}
                      className={cn(
                        'min-h-[76px] rounded-lg border p-4 text-left transition-colors cursor-pointer space-y-1',
                        role === 'guardian'
                          ? 'border-primary bg-primary-soft text-primary-strong'
                          : 'border-border bg-surface hover:bg-surface-muted',
                      )}
                    >
                      <div className="flex items-center gap-2 font-semibold text-base">
                        <Users className="w-5 h-5 shrink-0" aria-hidden="true" />
                        <span>{t('register.roles.guardian.title')}</span>
                      </div>
                      <p className="text-xs text-text-secondary">
                        {t('register.roles.guardian.description')}
                      </p>
                    </button>
                  </div>
                </fieldset>
              )}

              <Input
                id="register-display-name"
                name="display_name"
                label={t('fields.displayName.label')}
                description={t('fields.displayName.hint')}
                autoComplete="name"
                required
                value={displayName}
                onChange={(e) => {
                  setDisplayName(e.target.value);
                }}
              />

              <Input
                id="register-username"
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

              <Select
                id="register-locale"
                label={t('fields.preferredLocale.label')}
                options={languageOptions}
                value={preferredLocale}
                onChange={(e) => {
                  setPreferredLocale(e.target.value);
                }}
              />

              <div className="space-y-1.5">
                <Input
                  id="register-password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  label={t('fields.password.label')}
                  description={t('fields.password.policy', { min: MIN_PASSPHRASE_LENGTH })}
                  autoComplete="new-password"
                  required
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                  }}
                />
                <div className="flex items-center justify-between gap-2">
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
                  <span className="text-xs text-text-muted">
                    {t('fields.password.counter', {
                      count: password.length,
                      min: MIN_PASSPHRASE_LENGTH,
                    })}
                  </span>
                </div>
              </div>

              <Button type="submit" size="lg" fullWidth loading={submitting}>
                {t('register.submit')}
              </Button>
            </form>

            <p className="mt-6 text-sm text-text-secondary text-center">
              {t('register.hasAccount')}{' '}
              <Link to="/login" className="font-semibold text-primary-strong hover:underline">
                {t('register.loginLink')}
              </Link>
            </p>
          </CardContent>
        </Card>
      </PageContainer>
    </PublicLayout>
  );
}
