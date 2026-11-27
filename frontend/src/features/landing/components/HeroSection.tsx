import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, PhoneIncoming, Shield, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';

/**
 * Hero section with clear value proposition, real CTA destinations,
 * and an explicitly labelled illustrative product concept card.
 */
export function HeroSection(): ReactElement {
  const { t } = useTranslation('landing');

  return (
    <section className="py-12 sm:py-16 lg:py-20 border-b border-border bg-surface">
      <PageContainer>
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <Badge variant="warning">{t('hero.badge')}</Badge>

            <h1 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tight text-text-primary leading-[1.12]">
              {t('hero.title')}
            </h1>

            <p className="text-lg sm:text-xl text-text-secondary max-w-2xl leading-relaxed">
              {t('hero.subtitle')}
            </p>

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-2">
              <Link to="/system" className="inline-flex">
                <Button
                  size="lg"
                  fullWidth
                  rightIcon={<ArrowRight className="w-4 h-4" />}
                >
                  {t('hero.primaryCta')}
                </Button>
              </Link>
              <a href="#workflow" className="inline-flex">
                <Button variant="outline" size="lg" fullWidth>
                  {t('hero.secondaryCta')}
                </Button>
              </a>
            </div>
          </div>

          {/* Restrained, explicitly labelled product concept visual */}
          <div className="lg:col-span-5">
            <Card className="border-primary-border bg-primary-soft/35">
              <CardContent className="p-6 space-y-5">
                <p className="text-xs font-semibold uppercase tracking-wide text-primary-strong">
                  {t('hero.conceptLabel')}
                </p>

                <div className="rounded-lg border border-border bg-surface p-4 flex items-center gap-3.5 shadow-xs">
                  <div
                    aria-hidden="true"
                    className="w-11 h-11 rounded-full bg-primary-soft text-primary flex items-center justify-center shrink-0"
                  >
                    <PhoneIncoming className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="font-display text-base font-bold text-text-primary">
                      {t('hero.conceptCallTitle')}
                    </p>
                    <p className="text-xs text-text-secondary">
                      Detect &rarr; Intervene &rarr; Connect
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-border bg-surface p-3.5 space-y-1">
                    <Shield className="w-5 h-5 text-primary" aria-hidden="true" />
                    <p className="text-sm font-semibold text-text-primary">Voice Guidance</p>
                    <p className="text-xs text-text-muted">Planned (Module 06)</p>
                  </div>
                  <div className="rounded-lg border border-border bg-surface p-3.5 space-y-1">
                    <Users className="w-5 h-5 text-primary" aria-hidden="true" />
                    <p className="text-sm font-semibold text-text-primary">Family Alerts</p>
                    <p className="text-xs text-text-muted">Planned (Module 07)</p>
                  </div>
                </div>

                <p className="text-sm text-text-secondary leading-relaxed">
                  {t('hero.conceptCallNote')}
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </PageContainer>
    </section>
  );
}
