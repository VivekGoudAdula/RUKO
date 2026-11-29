import type { ReactElement } from 'react';
import { PageContainer } from '@/components/layout/PageContainer';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { ComingInPhase3Section } from '@/features/phase/ComingInPhase3Section';
import { useProductFeatures } from '@/features/phase/ProductPhaseContext';
import { HeroSection } from '../components/HeroSection';
import { ProblemSection } from '../components/ProblemSection';
import { WorkflowSection } from '../components/WorkflowSection';
import { UserExperiencesSection } from '../components/UserExperiencesSection';
import { LanguageSection } from '../components/LanguageSection';
import { PrototypeStatusSection } from '../components/PrototypeStatusSection';

/**
 * RUKO public landing page composing all Module 01 sections.
 */
export function LandingPage(): ReactElement {
  const { features } = useProductFeatures();

  return (
    <PublicLayout hideHeader>
      <HeroSection />
      <ProblemSection />
      <WorkflowSection />
      <UserExperiencesSection />
      <LanguageSection />
      {!features.phase3Enabled && (
        <section className="py-8">
          <PageContainer>
            <ComingInPhase3Section />
          </PageContainer>
        </section>
      )}
      <PrototypeStatusSection />
    </PublicLayout>
  );
}
