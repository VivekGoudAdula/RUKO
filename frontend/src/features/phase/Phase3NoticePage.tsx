import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { Clock, Shield } from 'lucide-react';
import { PageContainer } from '@/components/layout/PageContainer';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/Card';
import { useAuth } from '@/features/auth/context/AuthContext';

export interface Phase3NoticePageProps {
  title?: string;
  description?: string;
}

/**
 * Clear Phase 3 availability screen shown for disabled Phase 3 routes
 * and existing guardian accounts when RUKO_PRODUCT_PHASE=2.
 */
export function Phase3NoticePage({
  title = 'Guardian & Family Features — Coming in Round 3',
  description = 'Your account and permissions are safely preserved. Guardian pairing, family alerts, and remote safety checks are scheduled for Round 3 and are disabled in the current Round 2 release.',
}: Phase3NoticePageProps): ReactElement {
  const { user, logout } = useAuth();
  const isGuardian = user?.role === 'guardian';

  return (
    <PageContainer size="narrow" className="py-8 space-y-6">
      <Card>
        <CardHeader className="space-y-2">
          <div className="flex items-center gap-2">
            <Badge variant="neutral">Round 3 · Scheduled</Badge>
          </div>
          <h1 className="text-2xl font-display font-bold leading-tight tracking-tight text-text-primary flex items-center gap-2.5">
            <Clock className="w-6 h-6 text-primary shrink-0" aria-hidden="true" />
            <span>{title}</span>
          </h1>
          <CardDescription className="text-base leading-relaxed">{description}</CardDescription>
        </CardHeader>

        <CardContent className="space-y-4">
          <Alert variant="info" title="Active in Round 2 (RUKO Core)">
            RUKO Round 2 focuses on standalone elder protection: Listen, Understand, Warn, and
            Report. Protected WebRTC calling, speakerphone monitoring, scam detection, spoken
            warnings, and incident PDF reporting remain active.
          </Alert>

          {isGuardian ? (
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/settings/profile">
                <Button type="button" variant="outline">
                  Account profile
                </Button>
              </Link>
              <Button
                type="button"
                variant="secondary"
                onClick={() => {
                  void logout();
                }}
              >
                Sign out
              </Button>
            </div>
          ) : (
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/protect">
                <Button type="button" leftIcon={<Shield className="w-4 h-4" />}>
                  Return to Protection Overview
                </Button>
              </Link>
            </div>
          )}
        </CardContent>
      </Card>
    </PageContainer>
  );
}
