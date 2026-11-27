import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';

export interface SkipLinkProps {
  targetId?: string;
}

/**
 * Accessible skip-to-main-content link for keyboard users.
 */
export function SkipLink({ targetId = 'main-content' }: SkipLinkProps): ReactElement {
  const { t } = useTranslation('navigation');

  return (
    <a
      href={`#${targetId}`}
      className="sr-only-focusable fixed top-3 left-3 z-[60] rounded-md bg-primary px-4 py-2.5 text-sm font-semibold text-text-inverse shadow-md"
    >
      {t('skipToContent')}
    </a>
  );
}
