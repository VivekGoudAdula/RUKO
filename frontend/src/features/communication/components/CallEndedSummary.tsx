import type { ReactElement } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, ArrowLeft, FileText, ShieldAlert, ShieldCheck } from 'lucide-react';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { createIncidentForSession } from '@/features/rescue/api/rescueApi';
import type { SenseRiskLevel } from '@/features/sense/types/sense';
import { cn } from '@/lib/cn';

export interface CallEndedSummaryProps {
  peerName: string;
  peerUsername: string;
  durationFormatted: string;
  peakRisk: SenseRiskLevel;
  detectedIndicators: string[];
  isRecipient: boolean;
  protectionSessionId: string | null;
  backTo: string;
}

/**
 * Clean post-call summary screen showing call duration, risk outcome,
 * plain-language indicators, incident report CTA, and return to dashboard.
 */
export function CallEndedSummary({
  peerName,
  peerUsername,
  durationFormatted,
  peakRisk,
  detectedIndicators,
  isRecipient,
  protectionSessionId,
  backTo,
}: CallEndedSummaryProps): ReactElement {
  const navigate = useNavigate();
  const suspiciousDetected = peakRisk === 'high' || peakRisk === 'elevated';

  return (
    <div className="min-h-screen bg-background text-text-primary flex flex-col">
      <header className="px-4 sm:px-6 h-16 flex items-center justify-between border-b border-border bg-surface">
        <RukoLogo size="sm" />
      </header>

      <main className="flex-1 flex items-center justify-center p-4 sm:p-6">
        <Card className="w-full max-w-lg">
          <CardHeader className="text-center space-y-2">
            <div
              className={cn(
                'mx-auto w-14 h-14 rounded-full flex items-center justify-center',
                peakRisk === 'high'
                  ? 'bg-red-100 text-red-700'
                  : peakRisk === 'elevated'
                    ? 'bg-amber-100 text-amber-800'
                    : 'bg-teal-100 text-teal-800',
              )}
            >
              {peakRisk === 'high' ? (
                <ShieldAlert className="w-7 h-7" aria-hidden="true" />
              ) : peakRisk === 'elevated' ? (
                <AlertTriangle className="w-7 h-7" aria-hidden="true" />
              ) : (
                <ShieldCheck className="w-7 h-7" aria-hidden="true" />
              )}
            </div>
            <CardTitle as="h2" className="text-2xl">
              Call ended
            </CardTitle>
            <p className="text-sm text-text-secondary">
              {peerName} (@{peerUsername}) &middot; {durationFormatted}
            </p>
          </CardHeader>

          <CardContent className="space-y-5">
            <Alert
              variant={peakRisk === 'high' ? 'danger' : peakRisk === 'elevated' ? 'warning' : 'info'}
              title={
                peakRisk === 'high'
                  ? 'Possible scam patterns detected'
                  : peakRisk === 'elevated'
                    ? 'Caution was advised during this call'
                    : 'No suspicious behaviour detected'
              }
            >
              {suspiciousDetected
                ? 'Do not share OTPs, banking details, or transfer money. Verify independently using a trusted number.'
                : 'RUKO monitored this call and did not detect coercive patterns.'}
            </Alert>

            {detectedIndicators.length > 0 && (
              <div className="rounded-lg border border-border bg-surface-muted/40 p-4 space-y-2">
                <p className="text-sm font-semibold text-text-primary">Detected warning signs</p>
                <ul className="list-disc list-inside space-y-1 text-sm text-text-secondary">
                  {detectedIndicators.map((indicator) => (
                    <li key={indicator}>{indicator}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex flex-col gap-3 pt-1">
              {isRecipient && protectionSessionId && (
                <Button
                  type="button"
                  size="lg"
                  fullWidth
                  variant={suspiciousDetected ? 'primary' : 'outline'}
                  leftIcon={<FileText className="w-5 h-5" />}
                  onClick={() => {
                    void createIncidentForSession(protectionSessionId, 'webrtc').then((res) => {
                      if (res.ok) {
                        navigate(`/protect/incidents/${res.data.id}`);
                      }
                    });
                  }}
                >
                  Prepare incident report
                </Button>
              )}

              <Button
                type="button"
                size="lg"
                fullWidth
                variant="secondary"
                leftIcon={<ArrowLeft className="w-5 h-5" />}
                onClick={() => {
                  navigate(backTo);
                }}
              >
                Return to dashboard
              </Button>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
