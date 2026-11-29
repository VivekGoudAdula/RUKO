import { useEffect, useState, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, FileText } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { listIncidents } from '../api/rescueApi';
import { ReportingGuidance } from '../components/ReportingGuidance';
import type { Incident } from '../types/rescue';

export function IncidentsListPage(): ReactElement {
  const { t } = useTranslation('rescue');
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void listIncidents().then((res) => {
      if (res.ok) {
        setIncidents(res.data);
      } else {
        setError(res.error);
      }
    });
  }, []);

  return (
    <ElderLayout title={t('list.title')} backTo="/protect" backLabel={t('list.backLabel')}>
      <ReportingGuidance />

      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle as="h2" className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary" aria-hidden="true" />
            <span>{t('list.savedTitle')}</span>
          </CardTitle>
          <CardDescription>{t('list.savedSubtitle')}</CardDescription>
        </CardHeader>
        <CardContent>
          {incidents.length === 0 ? (
            <p className="text-sm text-text-secondary">{t('list.empty')}</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {incidents.map((inc) => (
                <Link
                  key={inc.id}
                  to={`/protect/incidents/${inc.id}`}
                  className="flex items-center justify-between rounded-lg border border-border p-4 hover:bg-surface-muted"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-text-primary">
                        {inc.incident_category.replace(/_/g, ' ')}
                      </span>
                      <Badge variant="neutral">{inc.lifecycle_state}</Badge>
                    </div>
                    <p className="text-xs text-text-secondary">
                      {new Date(inc.created_at).toLocaleString()} · {inc.source_mode}
                    </p>
                  </div>
                  <ChevronRight className="w-5 h-5 text-text-secondary" aria-hidden="true" />
                </Link>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </ElderLayout>
  );
}
