import { PRODUCT_PHASE } from '@/config/appConfig';

export type ProductPhase = 2 | 3;

export interface FeatureFlags {
  productPhase: ProductPhase;
  phase3Enabled: boolean;

  // Phase 2 — Active release
  incomingCallScreening: boolean;
  protectedWebRtcCalling: boolean;
  speakerphoneMonitoring: boolean;
  multilingualSpeechRecognition: boolean;
  coercionDetection: boolean;
  spokenSafetyWarnings: boolean;
  incidentReporting: boolean;
  evaluationLab: boolean;

  // Phase 3 — Future release
  guardianExperience: boolean;
  guardianPairing: boolean;
  guardianDashboard: boolean;
  automaticFamilyAlerts: boolean;
  guardianSafetyChecks: boolean;
  aiCallerTakeover: boolean;
  outgoingVoiceReplacement: boolean;
}

/**
 * Build deterministic feature flags for a given product phase.
 */
export function getFeatureFlagsForPhase(phase: ProductPhase = PRODUCT_PHASE): FeatureFlags {
  const phase3 = phase >= 3;
  return {
    productPhase: phase,
    phase3Enabled: phase3,
    incomingCallScreening: true,
    protectedWebRtcCalling: true,
    speakerphoneMonitoring: true,
    multilingualSpeechRecognition: true,
    coercionDetection: true,
    spokenSafetyWarnings: true,
    incidentReporting: true,
    evaluationLab: true,
    guardianExperience: phase3,
    guardianPairing: phase3,
    guardianDashboard: phase3,
    automaticFamilyAlerts: phase3,
    guardianSafetyChecks: phase3,
    aiCallerTakeover: phase3,
    outgoingVoiceReplacement: phase3,
  };
}

/**
 * Map backend snake_case feature dictionary to frontend camelCase FeatureFlags.
 */
export function mergeBackendFeatures(
  productPhase: number | undefined,
  backendFeatures: Record<string, boolean | number> | undefined,
): FeatureFlags {
  const phase: ProductPhase = productPhase === 3 ? 3 : 2;
  const base = getFeatureFlagsForPhase(phase);
  if (!backendFeatures) {
    return base;
  }

  return {
    ...base,
    productPhase: phase,
    phase3Enabled: Boolean(backendFeatures['phase3_enabled'] ?? base.phase3Enabled),
    guardianExperience: Boolean(backendFeatures['guardian_experience'] ?? base.guardianExperience),
    guardianPairing: Boolean(backendFeatures['guardian_pairing'] ?? base.guardianPairing),
    guardianDashboard: Boolean(backendFeatures['guardian_dashboard'] ?? base.guardianDashboard),
    automaticFamilyAlerts: Boolean(
      backendFeatures['automatic_family_alerts'] ?? base.automaticFamilyAlerts,
    ),
    guardianSafetyChecks: Boolean(
      backendFeatures['guardian_safety_checks'] ?? base.guardianSafetyChecks,
    ),
    aiCallerTakeover: Boolean(backendFeatures['ai_caller_takeover'] ?? base.aiCallerTakeover),
    outgoingVoiceReplacement: Boolean(
      backendFeatures['outgoing_voice_replacement'] ?? base.outgoingVoiceReplacement,
    ),
  };
}
