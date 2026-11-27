import type { ReactElement } from 'react';
import { Check } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';

/**
 * Dual-persona overview (Elder & Guardian), clearly marked as planned experiences.
 */
export function UserExperiencesSection(): ReactElement {
  const { t } = useTranslation('landing');

  const elderPoints = t('personas.elder.points', { returnObjects: true }) as string[];
  const guardianPoints = t('personas.guardian.points', { returnObjects: true }) as string[];

  return (
    <section className="py-14 sm:py-16">
      <PageContainer>
        <div className="max-w-2xl space-y-2 mb-10">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-text-primary">
            {t('personas.heading')}
          </h2>
          <p className="text-base text-text-secondary leading-relaxed">
            {t('personas.subheading')}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {[
            {
              badge: t('personas.elder.badge'),
              title: t('personas.elder.title'),
              points: Array.isArray(elderPoints) ? elderPoints : [],
            },
            {
              badge: t('personas.guardian.badge'),
              title: t('personas.guardian.title'),
              points: Array.isArray(guardianPoints) ? guardianPoints : [],
            },
          ].map((persona) => (
            <Card key={persona.title}>
              <CardHeader>
                <div className="mb-2">
                  <Badge variant="neutral">{persona.badge}</Badge>
                </div>
                <CardTitle className="text-xl">{persona.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2.5">
                  {persona.points.map((point) => (
                    <li
                      key={point}
                      className="flex items-start gap-2.5 text-sm text-text-secondary leading-relaxed"
                    >
                      <Check
                        className="w-4 h-4 text-primary shrink-0 mt-1"
                        aria-hidden="true"
                      />
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          ))}
        </div>
      </PageContainer>
    </section>
  );
}
