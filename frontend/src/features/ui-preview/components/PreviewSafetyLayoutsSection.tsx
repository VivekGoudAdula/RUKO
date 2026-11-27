import { useState, type ReactElement } from 'react';
import { PhoneOff, ShieldCheck } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { ElderActionButton } from '@/components/accessibility/ElderActionButton';
import { ElderStatusPanel } from '@/components/accessibility/ElderStatusPanel';
import { LargeActionTile } from '@/components/accessibility/LargeActionTile';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { GuardianLayout } from '@/components/layout/GuardianLayout';
import { FeatureAvailabilityNotice } from '@/components/feedback/FeatureAvailabilityNotice';
import { RiskIndicator } from '@/components/safety/RiskIndicator';
import { SafetyInstructionCard } from '@/components/safety/SafetyInstructionCard';
import { VoiceActionButton, type VoiceActionState } from '@/components/safety/VoiceActionButton';
import { VoiceStatusDisplay } from '@/components/safety/VoiceStatusDisplay';

/**
 * Sections 9–13 of the Component Preview page:
 * Elder components, Risk presentation, Voice presentation (no mic), and Layout previews.
 */
export function PreviewSafetyLayoutsSection(): ReactElement {
  const [voiceState, setVoiceState] = useState<VoiceActionState>('idle');

  return (
    <div className="space-y-8">
      {/* 9. Elder Accessibility Components */}
      <Card>
        <CardHeader>
          <CardTitle>9. Elder Accessibility Components</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <ElderStatusPanel
            heading="Sample Elder Status Panel"
            explanation="Plain-language reassurance with large typography and clear icons."
            icon={<ShieldCheck className="w-6 h-6 text-primary" />}
            tone="safe"
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <ElderActionButton
              label="Sample Elder Action"
              supportingText="Minimum 64px height touch target"
              icon={<PhoneOff className="w-6 h-6" />}
              variant="danger"
            />
            <LargeActionTile
              icon={<ShieldCheck className="w-6 h-6" />}
              heading="Sample Large Action Tile"
              description="Accessible tile for elder workflows."
            />
          </div>
          <SafetyInstructionCard
            severity="urgent"
            title="Sample safety instruction (preview)"
            instruction="Do not transfer money or share OTPs. End the call and verify with family."
          />
        </CardContent>
      </Card>

      {/* 10. Risk Presentation */}
      <Card>
        <CardHeader>
          <CardTitle>10. Risk Presentation (Sample States Only)</CardTitle>
          <CardDescription>
            Visual presentation only — not connected to any risk engine.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <RiskIndicator
            level="low_detected"
            label="Low detected risk (sample)"
            explanation="Does not verify caller identity."
          />
          <RiskIndicator
            level="elevated"
            label="Elevated risk (sample)"
            explanation="Urgency cues detected in sample."
          />
          <RiskIndicator
            level="high"
            label="High risk (sample)"
            explanation="Coercive pressure pattern (illustrative)."
          />
          <RiskIndicator
            level="unavailable"
            label="Monitoring unavailable"
            explanation="Voice intelligence is planned for Module 05."
          />
        </CardContent>
      </Card>

      {/* 11. Voice Action Presentation */}
      <Card>
        <CardHeader>
          <CardTitle>11. Voice Presentation (No Microphone Access)</CardTitle>
          <CardDescription>
            Demonstrates visual states without requesting microphone permissions.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex flex-wrap gap-2">
            {(['idle', 'listening', 'processing', 'warning', 'unavailable'] as const).map(
              (st) => (
                <Button
                  key={st}
                  size="sm"
                  variant={voiceState === st ? 'primary' : 'outline'}
                  onClick={() => { setVoiceState(st); }}
                >
                  {st}
                </Button>
              ),
            )}
          </div>
          <VoiceActionButton
            state={voiceState}
            label={`Voice control (${voiceState})`}
            description="Presentation preview only — microphone not active."
          />
          <VoiceStatusDisplay
            statusLabel="Speech pipeline unavailable"
            detail="Planned for Module 04 — Ruko Voice."
            unavailable
          />
        </CardContent>
      </Card>

      {/* 12. Layout Previews */}
      <Card>
        <CardHeader>
          <CardTitle>12. Elder &amp; Guardian Layout Previews</CardTitle>
          <CardDescription>
            Shell demonstrations for future Modules 03 and 07.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-8">
          <ElderLayout title="Elder Layout Preview" previewMode>
            <FeatureAvailabilityNotice
              featureName="Active call protection"
              status="not_implemented"
              reason="Planned for Module 03–06. This preview demonstrates layout framing only."
            />
          </ElderLayout>

          <GuardianLayout
            title="Guardian Layout Preview"
            subtitle="Demonstrates desktop sidebar and mobile stacking."
            previewMode
          >
            <FeatureAvailabilityNotice
              featureName="Real-time guardian alerts"
              status="not_implemented"
              reason="Planned for Module 07. No live alerts are active."
            />
          </GuardianLayout>
        </CardContent>
      </Card>
    </div>
  );
}
