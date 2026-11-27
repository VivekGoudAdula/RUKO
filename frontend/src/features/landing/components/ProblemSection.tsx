import type { ReactElement } from 'react';
import { Clock, Landmark, ShieldAlert, UserX } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { PageContainer } from '@/components/layout/PageContainer';

const PROBLEM_KEYS = [
  { key: 'authority', icon: <ShieldAlert className="w-5 h-5 text-primary" /> },
  { key: 'pressure', icon: <Clock className="w-5 h-5 text-primary" /> },
  { key: 'isolation', icon: <UserX className="w-5 h-5 text-primary" /> },
  { key: 'financial', icon: <Landmark className="w-5 h-5 text-primary" /> },
] as const;

/**
 * Concise problem overview explaining psychological manipulation in voice scams.
 */
export function ProblemSection(): ReactElement {
  const { t } = useTranslation('landing');

  return (
    <section className="py-14 sm:py-16">
      <PageContainer>
        <div className="max-w-2xl space-y-2 mb-10">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-text-primary">
            {t('problem.heading')}
          </h2>
          <p className="text-base text-text-secondary leading-relaxed">
            {t('problem.subheading')}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {PROBLEM_KEYS.map(({ key, icon }) => (
            <div
              key={key}
              className="rounded-lg border border-border bg-surface p-6 space-y-3"
            >
              <div
                aria-hidden="true"
                className="w-10 h-10 rounded-md bg-primary-soft flex items-center justify-center"
              >
                {icon}
              </div>
              <h3 className="font-display text-lg font-semibold text-text-primary">
                {t(`problem.items.${key}.title`)}
              </h3>
              <p className="text-sm text-text-secondary leading-relaxed">
                {t(`problem.items.${key}.description`)}
              </p>
            </div>
          ))}
        </div>
      </PageContainer>
    </section>
  );
}
