import type { ReactElement } from 'react';
import { ExternalLink, PhoneCall } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Alert } from '@/components/ui/Alert';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';

/**
 * Official Government of India cybercrime reporting options (1930 & cybercrime.gov.in).
 * Never claims RUKO automatically files an official complaint.
 */
export function ReportingGuidance(): ReactElement {
  const { t } = useTranslation('rescue');

  return (
    <Card>
      <CardHeader>
        <CardTitle as="h2">{t('guidance.title')}</CardTitle>
        <CardDescription>{t('guidance.subtitle')}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <a
            href="tel:1930"
            className="min-h-[48px] inline-flex items-center justify-center gap-2 rounded-lg bg-danger px-4 py-3 text-base font-semibold text-text-inverse hover:bg-danger-strong"
          >
            <PhoneCall className="w-5 h-5" aria-hidden="true" />
            <span>{t('guidance.call1930')}</span>
          </a>

          <a
            href="https://www.cybercrime.gov.in/"
            target="_blank"
            rel="noopener noreferrer"
            className="min-h-[48px] inline-flex items-center justify-center gap-2 rounded-lg border-2 border-primary bg-primary-soft px-4 py-3 text-base font-semibold text-primary hover:bg-primary/10"
          >
            <ExternalLink className="w-5 h-5" aria-hidden="true" />
            <span>{t('guidance.openPortal')}</span>
          </a>
        </div>

        <Alert variant="info" title={t('guidance.noticeTitle')}>
          {t('guidance.noticeBody')}
        </Alert>
      </CardContent>
    </Card>
  );
}
