import type { ReactElement } from 'react';
import { PublicLayout } from '@/components/layout/PublicLayout';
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
  return (
    <PublicLayout>
      <HeroSection />
      <ProblemSection />
      <WorkflowSection />
      <UserExperiencesSection />
      <LanguageSection />
      <PrototypeStatusSection />
    </PublicLayout>
  );
}
