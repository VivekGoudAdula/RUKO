import { createContext } from 'react';
import type { AccessibilityPreferences, TextSizeOption } from '../types/accessibility';

export interface AccessibilityContextValue {
  preferences: AccessibilityPreferences;
  setTextSize: (textSize: TextSizeOption) => void;
  setEnhancedContrast: (enabled: boolean) => void;
  setReducedMotion: (enabled: boolean) => void;
  setElderControls: (enabled: boolean) => void;
  resetPreferences: () => void;
}

export const AccessibilityContext = createContext<AccessibilityContextValue | null>(null);
