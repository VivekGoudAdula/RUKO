import { useCallback, useEffect, useState, type ReactElement } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowRight, Save } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  getIncident,
  getIncidentEvidence,
  patchIncidentEvidence,
  patchIncidentReport,
} from '../api/rescueApi';
import { EvidenceReview } from '../components/EvidenceReview';
import type { Incident, IncidentEvidenceItem, YesNoUnknown } from '../types/rescue';

export function IncidentDetailPage(): ReactElement {
  const { incidentId } = useParams<{ incidentId: string }>();
  const { t } = useTranslation('rescue');
  const [incident, setIncident] = useState<Incident | null>(null);
  const [evidence, setEvidence] = useState<IncidentEvidenceItem[]>([]);
  const [claimedIdentity, setClaimedIdentity] = useState('Unknown');
  const [callerPhone, setCallerPhone] = useState('Not provided');
  const [moneyRequested, setMoneyRequested] = useState<YesNoUnknown>('unknown');
  const [moneyTransferred, setMoneyTransferred] = useState<YesNoUnknown>('unknown');
  const [lossAmount, setLossAmount] = useState('Unknown');
  const [txRef, setTxRef] = useState('Not provided');
  const [description, setDescription] = useState('');
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!incidentId) return;
    const [incRes, evRes] = await Promise.all([
      getIncident(incidentId),
      getIncidentEvidence(incidentId),
    ]);
    if (incRes.ok) {
      setIncident(incRes.data);
      const r = incRes.data.report;
      if (r) {
        setClaimedIdentity(r.caller_claimed_identity);
        setCallerPhone(r.caller_phone_manual);
        setMoneyRequested(r.money_requested);
        setMoneyTransferred(r.money_transferred);
        setLossAmount(r.confirmed_loss_amount);
        setTxRef(r.transaction_reference);
        setDescription(r.user_description);
      }
    } else {
      setError(incRes.error);
    }
    if (evRes.ok) {
      setEvidence(evRes.data);
    }
  }, [incidentId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSaveDetails = async (): Promise<void> => {
    if (!incidentId) return;
    setError(null);
    setSavedNotice(null);
    const res = await patchIncidentReport(incidentId, {
      caller_claimed_identity: claimedIdentity,
      caller_phone_manual: callerPhone,
      money_requested: moneyRequested,
      money_transferred: moneyTransferred,
      confirmed_loss_amount: lossAmount,
      transaction_reference: txRef,
      user_description: description,
    });
    if (res.ok) {
      setIncident(res.data);
      setSavedNotice(t('detail.savedNotice'));
    } else {
      setError(res.error);
    }
  };

  const handleToggleEvidence = async (evId: string, included: boolean): Promise<void> => {
    if (!incidentId) return;
    const res = await patchIncidentEvidence(incidentId, [{ evidence_id: evId, included }]);
    if (res.ok) {
      setEvidence(res.data);
    }
  };

  return (
    <ElderLayout
      title={t('detail.title')}
      backTo="/protect/incidents"
      backLabel={t('detail.backLabel')}
    >
      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}
      {savedNotice && <Alert variant="info">{savedNotice}</Alert>}

      {incident && (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle as="h2">{t('detail.summaryTitle')}</CardTitle>
                <Badge variant="neutral">{incident.lifecycle_state}</Badge>
              </div>
              <CardDescription>
                {incident.source_mode} · {new Date(incident.started_at).toLocaleString()}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                <div>
                  <label className="block font-medium mb-1">{t('detail.fields.claimedIdentity')}</label>
                  <input
                    type="text"
                    value={claimedIdentity}
                    onChange={(e) => {
                      setClaimedIdentity(e.target.value);
                    }}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">{t('detail.fields.callerPhone')}</label>
                  <input
                    type="text"
                    value={callerPhone}
                    onChange={(e) => {
                      setCallerPhone(e.target.value);
                    }}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">{t('detail.fields.moneyRequested')}</label>
                  <select
                    value={moneyRequested}
                    onChange={(e) => {
                      setMoneyRequested(e.target.value as YesNoUnknown);
                    }}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2"
                  >
                    <option value="unknown">Unknown</option>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                    <option value="not_provided">Not provided</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium mb-1">{t('detail.fields.moneyTransferred')}</label>
                  <select
                    value={moneyTransferred}
                    onChange={(e) => {
                      setMoneyTransferred(e.target.value as YesNoUnknown);
                    }}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2"
                  >
                    <option value="unknown">Unknown</option>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                    <option value="not_provided">Not provided</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium mb-1">{t('detail.fields.lossAmount')}</label>
                  <input
                    type="text"
                    value={lossAmount}
                    onChange={(e) => {
                      setLossAmount(e.target.value);
                    }}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">{t('detail.fields.txRef')}</label>
                  <input
                    type="text"
                    value={txRef}
                    onChange={(e) => {
                      setTxRef(e.target.value);
                    }}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium mb-1">
                  {t('detail.fields.description')}
                </label>
                <textarea
                  rows={3}
                  value={description}
                  onChange={(e) => {
                    setDescription(e.target.value);
                  }}
                  className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
                />
              </div>

              <div className="flex flex-wrap gap-3">
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  leftIcon={<Save className="w-4 h-4" />}
                  onClick={() => {
                    void handleSaveDetails();
                  }}
                >
                  {t('detail.saveButton')}
                </Button>
                <Link
                  to={`/protect/incidents/${incident.id}/report`}
                  className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-text-inverse hover:bg-primary-hover"
                >
                  <span>{t('detail.nextReportButton')}</span>
                  <ArrowRight className="w-4 h-4" aria-hidden="true" />
                </Link>
              </div>
            </CardContent>
          </Card>

          <EvidenceReview
            items={evidence}
            onToggleInclude={(evId, inc) => {
              void handleToggleEvidence(evId, inc);
            }}
          />
        </>
      )}
    </ElderLayout>
  );
}
