import { useState, type FormEvent, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { GuardianLayout } from '@/components/layout/GuardianLayout';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { apiPost } from '@/services/apiClient';
import type { GuardianLink } from '@/types/api';

/**
 * Guardian pairing code redemption page.
 * Creates a pending link that requires explicit elder approval before activation.
 */
export function GuardianConnectPage(): ReactElement {
  const { t } = useTranslation('family');

  const [code, setCode] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdLink, setCreatedLink] = useState<GuardianLink | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const res = await apiPost<GuardianLink>('/guardians/pair', {
      code: code.trim(),
    });
    setSubmitting(false);

    if (!res.ok) {
      setError(res.error);
      return;
    }

    setCreatedLink(res.data);
    setCode('');
  };

  return (
    <GuardianLayout title={t('guardian.connectTitle')} subtitle={t('guardian.connectSubtitle')}>
      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      {createdLink && (
        <Alert variant="success" role="status" title={t('guardian.pairSuccessTitle')}>
          {t('guardian.pairSuccessBody', { elder: createdLink.elder_display_name })}
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle as="h2">{t('guardian.formTitle')}</CardTitle>
          <CardDescription>{t('guardian.formDescription')}</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              void handleSubmit(e);
            }}
            className="space-y-4 max-w-md"
          >
            <Input
              id="guardian-pairing-code"
              label={t('guardian.codeLabel')}
              description={t('guardian.codeHint')}
              required
              value={code}
              onChange={(e) => {
                setCode(e.target.value);
              }}
            />
            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" size="lg" loading={submitting}>
                {t('guardian.submitCode')}
              </Button>
              <Link
                to="/guardian"
                className="min-h-[44px] inline-flex items-center px-3 text-sm font-semibold text-primary-strong hover:underline"
              >
                {t('guardian.backToDashboard')}
              </Link>
            </div>
          </form>
        </CardContent>
      </Card>
    </GuardianLayout>
  );
}
