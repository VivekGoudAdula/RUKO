import { useEffect, useRef, useState } from 'react';
import type { InterventionRequest } from '@/features/interrupt/types/interrupt';
import type { RiskAssessment, SenseRiskLevel } from '@/features/sense/types/sense';
import type { VoicePipelineState } from '@/features/voice/types/voice';

export type ScreenRiskTone = 'normal' | 'elevated' | 'high' | 'unavailable';

export interface ScreenRiskPresentation {
  tone: ScreenRiskTone;
  statusLabel: string;
  headline: string;
  instruction: string;
  containerClass: string;
  badgeClass: string;
}

const PLAIN_SIGNAL_LABELS: Record<string, string> = {
  authority_impersonation: 'Caller claimed to be an official or authority',
  arrest_threat: 'Caller threatened arrest or legal action',
  urgency_pressure: 'Caller pressured you to act immediately',
  secrecy: 'Caller asked you to keep this call secret',
  isolation: 'Caller discouraged speaking with family',
  money_demand: 'Caller demanded an urgent money transfer',
  credential_request: 'Caller asked for an OTP, PIN, or banking details',
  remote_access_request: 'Caller asked to install remote-access software',
  verification_avoidance: 'Caller discouraged independent verification',
  fear_intimidation: 'Caller used fear or intimidation tactics',
  relative_emergency: 'Caller claimed an urgent family emergency',
};

export function toPlainLanguageIndicator(code: string): string {
  return PLAIN_SIGNAL_LABELS[code] ?? code.replace(/_/g, ' ');
}

/**
 * Stabilizes RiskLevel transitions so escalations appear immediately while
 * brief silent/low segments do not cause jarring screen-color flickering.
 */
export function useStabilizedRiskLevel(
  assessment: RiskAssessment | null,
  active: boolean,
): SenseRiskLevel {
  const [stabilized, setStabilized] = useState<SenseRiskLevel>('low');
  const lastEscalatedAtRef = useRef<number>(0);
  const consecutiveLowerRef = useRef<number>(0);

  useEffect(() => {
    if (!active) {
      setStabilized('low');
      lastEscalatedAtRef.current = 0;
      consecutiveLowerRef.current = 0;
      return;
    }
    if (!assessment) return;

    const next = assessment.risk_level;
    if (next === 'unavailable') {
      setStabilized('unavailable');
      return;
    }

    const rank = (lvl: SenseRiskLevel): number =>
      lvl === 'high' ? 3 : lvl === 'elevated' ? 2 : lvl === 'low' ? 1 : 0;

    setStabilized((prev) => {
      if (rank(next) >= rank(prev)) {
        if (next === 'high' || next === 'elevated') {
          lastEscalatedAtRef.current = Date.now();
        }
        consecutiveLowerRef.current = 0;
        return next;
      }

      consecutiveLowerRef.current += 1;
      const elapsed = Date.now() - lastEscalatedAtRef.current;
      if (elapsed >= 6000 && consecutiveLowerRef.current >= 2) {
        consecutiveLowerRef.current = 0;
        return next;
      }
      return prev;
    });
  }, [assessment, active]);

  return stabilized;
}

function getHighRiskInstruction(
  assessment: RiskAssessment | null,
  intervention: InterventionRequest | null,
): string {
  if (intervention?.instruction) return intervention.instruction;
  const signals = new Set(assessment?.signals ?? []);
  if (signals.has('credential_request')) return 'Never share your OTP, PIN, or password.';
  if (signals.has('money_demand')) return 'Do not transfer money.';
  return 'End this call and verify independently.';
}

export function resolveScreenRiskPresentation(params: {
  monitoringRequested: boolean;
  hasConsent?: boolean | null;
  voiceState: VoicePipelineState;
  voiceError: string | null;
  stabilizedRisk: SenseRiskLevel;
  assessment: RiskAssessment | null;
  activeIntervention: InterventionRequest | null;
}): ScreenRiskPresentation {
  const {
    monitoringRequested,
    hasConsent,
    voiceState,
    voiceError,
    stabilizedRisk,
    assessment,
    activeIntervention,
  } = params;

  if (hasConsent === false) {
    return {
      tone: 'unavailable',
      statusLabel: 'Monitoring unavailable',
      headline: 'Monitoring consent required',
      instruction: 'Grant protection monitoring consent in Privacy & consent to enable screening.',
      containerClass: 'bg-slate-50 text-text-primary',
      badgeClass: 'bg-slate-200 text-slate-800 border-slate-300',
    };
  }

  if (!monitoringRequested) {
    return {
      tone: 'unavailable',
      statusLabel: 'Protection off',
      headline: 'Call protection is off',
      instruction: 'Enable protection below if you want RUKO to monitor this call.',
      containerClass: 'bg-slate-50 text-text-primary',
      badgeClass: 'bg-slate-200 text-slate-800 border-slate-300',
    };
  }

  if (voiceState === 'initializing') {
    return {
      tone: 'unavailable',
      statusLabel: 'Preparing protection',
      headline: 'Speech recognition is initializing',
      instruction: 'Please wait a moment while local speech recognition finishes loading.',
      containerClass: 'bg-slate-50 text-text-primary',
      badgeClass: 'bg-amber-100 text-amber-900 border-amber-300',
    };
  }

  if (voiceState === 'unavailable' || voiceState === 'error' || stabilizedRisk === 'unavailable') {
    return {
      tone: 'unavailable',
      statusLabel: 'Monitoring unavailable',
      headline: 'Monitoring unavailable',
      instruction: voiceError ?? 'Audio monitoring is disconnected or speech recognition is unavailable.',
      containerClass: 'bg-slate-50 text-text-primary',
      badgeClass: 'bg-red-100 text-red-900 border-red-300',
    };
  }

  if (stabilizedRisk === 'high') {
    return {
      tone: 'high',
      statusLabel: 'Possible scam detected',
      headline: 'Possible scam detected',
      instruction: getHighRiskInstruction(assessment, activeIntervention),
      containerClass: 'bg-red-50 text-red-950',
      badgeClass: 'bg-red-600 text-white border-red-700',
    };
  }

  if (stabilizedRisk === 'elevated') {
    return {
      tone: 'elevated',
      statusLabel: 'Caution',
      headline: 'Be careful',
      instruction:
        activeIntervention?.instruction ??
        'Be careful. Verify the caller before sharing information.',
      containerClass: 'bg-amber-50 text-amber-950',
      badgeClass: 'bg-amber-500 text-white border-amber-600',
    };
  }

  return {
    tone: 'normal',
    statusLabel: 'Protection active',
    headline: 'Protection active',
    instruction: 'RUKO is listening silently for signs of pressure or coercion.',
    containerClass: 'bg-teal-50/70 text-text-primary',
    badgeClass: 'bg-teal-600 text-white border-teal-700',
  };
}
