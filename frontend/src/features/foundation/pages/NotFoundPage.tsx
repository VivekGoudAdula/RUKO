import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { PageContainer } from '@/components/layout/PageContainer';
import { Button } from '@/components/ui/Button';

/**
 * Accessible 404 Not Found page wrapped in PublicLayout.
 */
export function NotFoundPage(): ReactElement {
  const { t } = useTranslation('common');

  return (
    <PublicLayout>
      <PageContainer size="narrow" className="py-20 text-center space-y-4">
        <p className="font-display text-6xl font-extrabold text-primary">404</p>
        <h1 className="font-display text-2xl font-bold text-text-primary">
          {t('errors.notFoundTitle')}
        </h1>
        <p className="text-base text-text-secondary max-w-md mx-auto leading-relaxed">
          {t('errors.notFoundDescription')}
        </p>
        <div className="pt-4">
          <Link to="/" className="inline-flex">
            <Button size="lg">{t('actions.backHome')}</Button>
          </Link>
        </div>
      </PageContainer>
    </PublicLayout>
  );
}
