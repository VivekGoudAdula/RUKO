import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Switch } from '@/components/ui/Switch';
import { Spinner } from '@/components/ui/Spinner';
import { apiGet, apiPatch } from '@/services/apiClient';
import type { ConsentHistoryItem, ConsentScope, ConsentState } from '@/types/api';

const POLICY_VERSION = 'prototype-v1';

/**
 * Privacy & explicit consent management page.
 * All consent scopes default to false unless explicitly granted by the user.
 */
export function PrivacySettingsPage(): ReactElement {
  const { t } = useTranslation('privacy');
  const [consents, setConsents] = useState<ConsentState[]>([]);
  const [history, setHistory] = useState<ConsentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [updatingScope, setUpdatingScope] = useState<ConsentScope | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    const [consentsRes, historyRes] = await Promise.all([
      apiGet<{ consents: ConsentState[] }>('/consents'),
      apiGet<{ history: ConsentHistoryItem[] }>('/consents/history'),
    ]);
    if (consentsRes.ok && Array.isArray(consentsRes.data.consents)) {
      setConsents(consentsRes.data.consents);
    } else if (!consentsRes.ok) {
      setError(consentsRes.error);
    }
    if (historyRes.ok && Array.isArray(historyRes.data.history)) {
      setHistory(historyRes.data.history);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleToggle = async (scope: ConsentScope, granted: boolean): Promise<void> => {
    setError(null);
    setUpdatingScope(scope);
    const result = await apiPatch<ConsentState>(`/consents/${scope}`, {
      granted,
      policy_version: POLICY_VERSION,
    });
    setUpdatingScope(null);

    if (!result.ok) {
      setError(result.error);
      return;
    }

    await loadData();
  };

  return (
    <PublicLayout>
      <PageContainer size="wide" className="py-5 space-y-5">
        <PageHeader title={t('title')} description={t('subtitle')} />

        <Alert variant="info" title={t('prototypeNotice.title')}>
          {t('prototypeNotice.body')}
        </Alert>

        {error && (
          <Alert variant="danger" role="alert">
            {error}
          </Alert>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle as="h2">{t('controls.title')}</CardTitle>
            <CardDescription>{t('controls.description')}</CardDescription>
          </CardHeader>
          <CardContent className="divide-y divide-border">
            {loading ? (
              <div className="py-6 flex items-center gap-3 text-text-secondary">
                <Spinner />
                <span>{t('loading')}</span>
              </div>
            ) : (
              consents.map((item) => (
                <div key={item.scope} className="py-2">
                  <Switch
                    id={`consent-${item.scope}`}
                    checked={item.granted}
                    disabled={updatingScope === item.scope}
                    onCheckedChange={(checked) => {
                      void handleToggle(item.scope, checked);
                    }}
                    label={t(`scopes.${item.scope}.label`)}
                    description={t(`scopes.${item.scope}.description`)}
                  />
                </div>
              ))
            )}
          </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader>
              <CardTitle as="h2">{t('history.title')}</CardTitle>
              <CardDescription>{t('history.description')}</CardDescription>
            </CardHeader>
            <CardContent>
              {history.length === 0 ? (
                <p className="text-sm text-text-secondary">{t('history.empty')}</p>
              ) : (
                <ul className="space-y-3">
                  {history.slice(0, 12).map((entry) => (
                    <li
                      key={entry.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-3 py-2.5 text-sm"
                    >
                      <div>
                        <p className="font-medium text-text-primary">
                          {t(`scopes.${entry.scope}.label`)}
                        </p>
                        <p className="text-xs text-text-muted">
                          {new Date(entry.recorded_at).toLocaleString()} · {entry.policy_version}
                        </p>
                      </div>
                      <Badge variant={entry.granted ? 'success' : 'neutral'}>
                        {entry.granted ? t('history.granted') : t('history.withdrawn')}
                      </Badge>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>
      </PageContainer>
    </PublicLayout>
  );
}
