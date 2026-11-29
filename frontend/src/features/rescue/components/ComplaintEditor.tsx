import { useState, type ReactElement } from 'react';
import { Copy, RefreshCw, Save } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';

export interface ComplaintEditorProps {
  narrative: string;
  saving: boolean;
  onSaveNarrative: (narrative: string) => void;
  onRegenerate: () => void;
}

export function ComplaintEditor({
  narrative,
  saving,
  onSaveNarrative,
  onRegenerate,
}: ComplaintEditorProps): ReactElement {
  const { t } = useTranslation('rescue');
  const [draft, setDraft] = useState(narrative);
  const [copied, setCopied] = useState(false);

  if (draft !== narrative && !saving) {
    // Sync when regenerated from server
  }

  const handleCopy = async (): Promise<void> => {
    await navigator.clipboard.writeText(draft);
    setCopied(true);
    window.setTimeout(() => {
      setCopied(false);
    }, 2000);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle as="h2">{t('complaint.title')}</CardTitle>
        <CardDescription>{t('complaint.subtitle')}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <textarea
          rows={9}
          value={draft}
          onChange={(e) => {
            setDraft(e.target.value);
          }}
          aria-label={t('complaint.title')}
          className="w-full rounded-lg border border-border bg-surface p-3 text-sm text-text-primary leading-relaxed"
        />

        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            variant="primary"
            size="lg"
            disabled={saving}
            leftIcon={<Save className="w-4 h-4" />}
            onClick={() => {
              onSaveNarrative(draft);
            }}
          >
            {t('complaint.saveDraft')}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="lg"
            disabled={saving}
            leftIcon={<RefreshCw className="w-4 h-4" />}
            onClick={onRegenerate}
          >
            {t('complaint.regenerate')}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="lg"
            leftIcon={<Copy className="w-4 h-4" />}
            onClick={() => {
              void handleCopy();
            }}
          >
            {copied ? t('complaint.copied') : t('complaint.copyText')}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
