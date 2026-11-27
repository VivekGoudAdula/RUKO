import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { PageContainer } from '@/components/layout/PageContainer';

const WORKFLOW_STEPS = [
  'detect',
  'intervene',
  'protect',
  'connect',
  'verify',
  'resolve',
] as const;

/**
 * Planned 6-stage protection workflow, explicitly marked as future capability.
 */
export function WorkflowSection(): ReactElement {
  const { t } = useTranslation('landing');

  return (
    <section id="workflow" className="py-14 sm:py-16 border-y border-border bg-surface">
      <PageContainer>
        <div className="max-w-2xl space-y-2 mb-10">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-text-primary">
            {t('workflow.heading')}
          </h2>
          <p className="text-base text-text-secondary leading-relaxed">
            {t('workflow.subheading')}
          </p>
        </div>

        <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {WORKFLOW_STEPS.map((step, index) => (
            <li
              key={step}
              className="rounded-lg border border-border bg-background p-6 space-y-2.5"
            >
              <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-primary-soft text-primary-strong text-sm font-bold">
                {index + 1}
              </span>
              <h3 className="font-display text-lg font-bold text-text-primary">
                {t(`workflow.steps.${step}.title`)}
              </h3>
              <p className="text-sm text-text-secondary leading-relaxed">
                {t(`workflow.steps.${step}.description`)}
              </p>
            </li>
          ))}
        </ol>
      </PageContainer>
    </section>
  );
}
