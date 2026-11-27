import type { ReactElement } from 'react';

export interface LiveAnnouncementProps {
  message: string;
  politeness?: 'polite' | 'assertive';
}

/**
 * Reusable screen-reader live-region announcement.
 * Use 'assertive' only for genuinely urgent safety alerts.
 */
export function LiveAnnouncement({
  message,
  politeness = 'polite',
}: LiveAnnouncementProps): ReactElement {
  return (
    <div
      role={politeness === 'assertive' ? 'alert' : 'status'}
      aria-live={politeness}
      aria-atomic="true"
      className="sr-only"
    >
      {message}
    </div>
  );
}
