import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert } from '@/components/ui/Alert';
import { PreviewPrimitivesSection } from '../components/PreviewPrimitivesSection';
import { PreviewSafetyLayoutsSection } from '../components/PreviewSafetyLayoutsSection';

/**
 * Developer-facing component preview route (/ui-preview).
 * Clearly labelled as component demonstrations, not active product features.
 */
export function UIPreviewPage(): ReactElement {
  return (
    <PublicLayout>
      <PageContainer className="py-10 space-y-8">
        <PageHeader
          title="UI Component Preview"
          description="Developer demonstration of RUKO Module 01 design tokens, primitives, safety presentations, and layouts."
          breadcrumb={
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
            >
              <ArrowLeft className="w-4 h-4" aria-hidden="true" />
              Return home
            </Link>
          }
        />

        <Alert variant="warning" title="Component demonstration route">
          All risk indicators, voice controls, and layout previews on this page use sample
          states only. No microphone capture, scam detection, or guardian alerts are active.
        </Alert>

        <PreviewPrimitivesSection />
        <PreviewSafetyLayoutsSection />
      </PageContainer>
    </PublicLayout>
  );
}
