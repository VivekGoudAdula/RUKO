import type { ReactElement } from 'react';
import { PhoneForwarded, ShieldCheck, Users } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';

const PHASE3_CAPABILITIES = [
  {
    id: 'family-shield',
    title: 'Family Shield',
    description: 'Connect trusted family members and receive coordinated support.',
    icon: <Users className="w-4 h-4 text-primary shrink-0" aria-hidden="true" />,
  },
  {
    id: 'guardian-connect',
    title: 'Guardian Connect',
    description: 'Enable family-assisted intervention and future call handoff.',
    icon: <PhoneForwarded className="w-4 h-4 text-primary shrink-0" aria-hidden="true" />,
  },
  {
    id: 'ruko-voice-defence',
    title: 'Ruko Voice Defence',
    description:
      'Allow RUKO to speak directly to suspicious callers in supported calling environments.',
    icon: <ShieldCheck className="w-4 h-4 text-primary shrink-0" aria-hidden="true" />,
  },
] as const;

/**
 * Compact, nonintrusive Phase 3 preview section.
 * Clearly labels future capabilities as unavailable in the current Phase 2 release.
 */
export function ComingInPhase3Section(): ReactElement {
  return (
    <Card className="border-dashed">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <CardTitle as="h2" className="text-lg">
            Coming in Round 3
          </CardTitle>
          <Badge variant="neutral">Unavailable in Round 2</Badge>
        </div>
        <CardDescription>
          Connect, Family Intervention, and Authorized Voice Takeover are built and reserved for
          Round 3.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {PHASE3_CAPABILITIES.map((item) => (
            <div
              key={item.id}
              className="rounded-lg border border-border bg-surface-muted/40 p-3.5 space-y-1.5"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-semibold text-sm text-text-primary">
                  {item.icon}
                  <span>{item.title}</span>
                </div>
                <span className="text-[11px] font-medium text-text-muted">Round 3</span>
              </div>
              <p className="text-xs text-text-secondary leading-relaxed">{item.description}</p>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
