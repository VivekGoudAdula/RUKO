import { useState, type FormEvent, type ReactElement } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useAuth } from '@/features/auth/context/AuthContext';
import { SUPPORTED_LANGUAGES } from '@/i18n/languageRegistry';
import { apiPatch } from '@/services/apiClient';
import type { UserPublic } from '@/types/api';

/**
 * User profile and session security management page.
 */
export function ProfileSettingsPage(): ReactElement {
  const { t, i18n } = useTranslation('profile');
  const { user, setUser, logoutAll } = useAuth();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState(user?.display_name ?? '');
  const [preferredLocale, setPreferredLocale] = useState(user?.preferred_locale ?? 'en-IN');
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!user) {
    return <></>;
  }

  const languageOptions = SUPPORTED_LANGUAGES.map((lang) => ({
    value: lang.locale,
    label: `${lang.nativeName} (${lang.englishName})`,
  }));

  const handleSave = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    setStatusMessage(null);
    setSaving(true);

    const result = await apiPatch<UserPublic>('/users/me', {
      display_name: displayName.trim(),
      preferred_locale: preferredLocale,
    });
    setSaving(false);

    if (!result.ok) {
      setError(result.error);
      return;
    }

    setUser(result.data);
    void i18n.changeLanguage(result.data.preferred_locale);
    setStatusMessage(t('savedMessage'));
  };

  const handleLogoutAll = async (): Promise<void> => {
    const result = await logoutAll();
    if (result.ok) {
      navigate('/login', { replace: true });
    } else {
      setError(result.error);
    }
  };

  return (
    <PublicLayout>
      <PageContainer size="wide" className="py-5 space-y-5">
        <PageHeader title={t('title')} description={t('subtitle')} />

        {statusMessage && (
          <Alert variant="success" role="status">
            {statusMessage}
          </Alert>
        )}
        {error && (
          <Alert variant="danger" role="alert">
            {error}
          </Alert>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          <Card className="lg:col-span-7">
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle as="h2">{t('accountSummary.title')}</CardTitle>
              <Badge variant="primary">
                {user.role === 'elder' ? t('roles.elder') : t('roles.guardian')}
              </Badge>
            </div>
            <CardDescription>
              {t('accountSummary.usernameLabel')}: <strong>{user.username}</strong>
            </CardDescription>
          </CardHeader>

          <CardContent>
            <form
              onSubmit={(e) => {
                void handleSave(e);
              }}
              className="space-y-5"
            >
              <Input
                id="profile-display-name"
                label={t('fields.displayName')}
                required
                value={displayName}
                onChange={(e) => {
                  setDisplayName(e.target.value);
                }}
              />

              <Select
                id="profile-locale"
                label={t('fields.preferredLocale')}
                options={languageOptions}
                value={preferredLocale}
                onChange={(e) => {
                  setPreferredLocale(e.target.value);
                }}
              />

              <Button type="submit" loading={saving}>
                {t('actions.save')}
              </Button>
            </form>
          </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader>
              <CardTitle as="h2">{t('security.title')}</CardTitle>
              <CardDescription>{t('security.description')}</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-wrap items-center gap-3">
              <Button
                type="button"
                variant="destructive"
                onClick={() => {
                  void handleLogoutAll();
                }}
              >
                {t('actions.logoutAll')}
              </Button>
              <Link
                to="/settings/privacy"
                className="min-h-[44px] inline-flex items-center px-3 text-sm font-semibold text-primary-strong hover:underline"
              >
                {t('actions.managePrivacy')}
              </Link>
            </CardContent>
          </Card>
        </div>
      </PageContainer>
    </PublicLayout>
  );
}
