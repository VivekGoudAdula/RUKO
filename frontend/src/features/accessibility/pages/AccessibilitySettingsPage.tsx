import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, RotateCcw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/cn';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Separator } from '@/components/ui/Separator';
import { Switch } from '@/components/ui/Switch';
import { SafetyInstructionCard } from '@/components/safety/SafetyInstructionCard';
import { useAccessibilityPreferences } from '../hooks/useAccessibilityPreferences';
import type { TextSizeOption } from '../types/accessibility';

/**
 * Accessibility settings page (/settings/accessibility).
 * All preferences apply immediately and persist in localStorage.
 */
export function AccessibilitySettingsPage(): ReactElement {
  const { t } = useTranslation('accessibility');
  const { t: tCommon } = useTranslation('common');
  const {
    preferences,
    setTextSize,
    setEnhancedContrast,
    setReducedMotion,
    setElderControls,
    resetPreferences,
  } = useAccessibilityPreferences();

  const textSizeOptions: { value: TextSizeOption; label: string }[] = [
    { value: 'standard', label: t('textSize.standard') },
    { value: 'large', label: t('textSize.large') },
    { value: 'extra-large', label: t('textSize.extraLarge') },
  ];

  return (
    <PublicLayout>
      <PageContainer size="default" className="py-10 space-y-6">
        <PageHeader
          title={t('title')}
          description={t('subtitle')}
          breadcrumb={
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
            >
              <ArrowLeft className="w-4 h-4" aria-hidden="true" />
              {tCommon('actions.backHome')}
            </Link>
          }
          actions={
            <Button
              variant="outline"
              onClick={resetPreferences}
              leftIcon={<RotateCcw className="w-4 h-4" />}
            >
              {tCommon('actions.reset')}
            </Button>
          }
        />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <Card className="lg:col-span-7">
            <CardContent className="p-6 space-y-6">
              {/* Text size */}
              <div className="space-y-2.5">
                <p className="text-base font-semibold text-text-primary">
                  {t('textSize.label')}
                </p>
                <p className="text-sm text-text-secondary">
                  {t('textSize.description')}
                </p>
                <div
                  role="group"
                  aria-label={t('textSize.label')}
                  className="grid grid-cols-3 gap-2.5 pt-1"
                >
                  {textSizeOptions.map((option) => {
                    const selected = preferences.textSize === option.value;
                    return (
                      <button
                        key={option.value}
                        type="button"
                        aria-pressed={selected}
                        onClick={() => { setTextSize(option.value); }}
                        className={cn(
                          'min-h-[48px] rounded-md border px-3 py-2 text-sm font-medium transition-colors cursor-pointer',
                          selected
                            ? 'border-primary bg-primary-soft text-primary-strong font-semibold'
                            : 'border-border-strong bg-surface text-text-primary hover:bg-surface-muted',
                        )}
                      >
                        {option.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <Separator />

              <Switch
                checked={preferences.enhancedContrast}
                onCheckedChange={setEnhancedContrast}
                label={t('enhancedContrast.label')}
                description={t('enhancedContrast.description')}
              />

              <Separator />

              <Switch
                checked={preferences.reducedMotion}
                onCheckedChange={setReducedMotion}
                label={t('reducedMotion.label')}
                description={t('reducedMotion.description')}
              />

              <Separator />

              <Switch
                checked={preferences.elderControls}
                onCheckedChange={setElderControls}
                label={t('elderControls.label')}
                description={t('elderControls.description')}
              />

              <Alert variant="info">{t('savedNotice')}</Alert>
            </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader>
              <CardTitle>{t('preview.heading')}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <SafetyInstructionCard
                title={t('preview.sampleTitle')}
                instruction={t('preview.sampleBody')}
                action={
                  <Button
                    size={preferences.elderControls ? 'elder' : 'lg'}
                    fullWidth
                  >
                    {t('preview.sampleAction')}
                  </Button>
                }
              />
            </CardContent>
          </Card>
        </div>
      </PageContainer>
    </PublicLayout>
  );
}
