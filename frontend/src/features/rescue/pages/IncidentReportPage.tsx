import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { CheckCircle2, Download, Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  confirmIncidentReview,
  deleteIncident,
  getIncident,
  patchIncidentReport,
  regenerateComplaint,
} from '../api/rescueApi';
import { ComplaintEditor } from '../components/ComplaintEditor';
import { ReportingGuidance } from '../components/ReportingGuidance';
import type { Incident } from '../types/rescue';

export function IncidentReportPage(): ReactElement {
  const { incidentId } = useParams<{ incidentId: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation('rescue');
  const [incident, setIncident] = useState<Incident | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!incidentId) return;
    const res = await getIncident(incidentId);
    if (res.ok) {
      setIncident(res.data);
    } else {
      setError(res.error);
    }
  }, [incidentId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSaveNarrative = async (narrative: string): Promise<void> => {
    if (!incidentId) return;
    setSaving(true);
    setError(null);
    const res = await patchIncidentReport(incidentId, { complaint_narrative: narrative });
    setSaving(false);
    if (res.ok) {
      setIncident(res.data);
    } else {
      setError(res.error);
    }
  };

  const handleRegenerate = async (): Promise<void> => {
    if (!incidentId) return;
    setSaving(true);
    setError(null);
    const res = await regenerateComplaint(incidentId);
    setSaving(false);
    if (res.ok) {
      setIncident(res.data);
    } else {
      setError(res.error);
    }
  };

  const handleConfirmReview = async (): Promise<void> => {
    if (!incidentId) return;
    setSaving(true);
    const res = await confirmIncidentReview(incidentId);
    setSaving(false);
    if (res.ok) {
      setIncident(res.data);
    } else {
      setError(res.error);
    }
  };

  const handleDelete = async (): Promise<void> => {
    if (!incidentId) return;
    const res = await deleteIncident(incidentId);
    if (res.ok) {
      navigate('/protect/incidents');
    } else {
      setError(res.error);
    }
  };

  const report = incident?.report;
  const isReviewed = report?.review_status === 'reviewed';

  return (
    <ElderLayout
      title={t('report.title')}
      backTo={incidentId ? `/protect/incidents/${incidentId}` : '/protect/incidents'}
      backLabel={t('report.backLabel')}
    >
      <ReportingGuidance />

      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      {incident && report && (
        <>
          <ComplaintEditor
            key={`${String(report.report_version)}-${String(report.complaint_narrative.length)}`}
            narrative={report.complaint_narrative}
            saving={saving}
            onSaveNarrative={(txt) => {
              void handleSaveNarrative(txt);
            }}
            onRegenerate={() => {
              void handleRegenerate();
            }}
          />

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle as="h2">{t('report.exportTitle')}</CardTitle>
                <Badge variant={isReviewed ? 'success' : 'warning'}>
                  {isReviewed ? t('report.reviewedBadge') : t('report.draftBadge')}
                </Badge>
              </div>
              <CardDescription>{t('report.exportSubtitle')}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-3">
                {!isReviewed && (
                  <Button
                    type="button"
                    variant="primary"
                    size="elder"
                    disabled={saving}
                    leftIcon={<CheckCircle2 className="w-5 h-5" />}
                    onClick={() => {
                      void handleConfirmReview();
                    }}
                  >
                    {t('report.confirmButton')}
                  </Button>
                )}

                <a
                  href={`/api/incidents/${incident.id}/report.pdf`}
                  download={`ruko-incident-${incident.id}.pdf`}
                  className="min-h-[48px] inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-base font-semibold text-text-inverse hover:bg-primary-hover"
                >
                  <Download className="w-5 h-5" aria-hidden="true" />
                  <span>{t('report.downloadPdf')}</span>
                </a>

                <a
                  href={`/api/incidents/${incident.id}/evidence.txt`}
                  download={`ruko-evidence-${incident.id}.txt`}
                  className="min-h-[48px] inline-flex items-center gap-2 rounded-lg border border-border px-4 py-3 text-sm font-semibold text-text-primary hover:bg-surface-muted"
                >
                  <Download className="w-4 h-4" aria-hidden="true" />
                  <span>UTF-8 Evidence (.txt)</span>
                </a>

                <Button
                  type="button"
                  variant="destructive"
                  size="lg"
                  leftIcon={<Trash2 className="w-4 h-4" />}
                  onClick={() => {
                    void handleDelete();
                  }}
                >
                  {t('report.deleteButton')}
                </Button>
              </div>

              <p className="text-xs text-text-secondary">{t('report.deleteNotice')}</p>
            </CardContent>
          </Card>
        </>
      )}
    </ElderLayout>
  );
}
