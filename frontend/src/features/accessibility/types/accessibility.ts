export type TextSizeOption = 'standard' | 'large' | 'extra-large';

export interface AccessibilityPreferences {
  textSize: TextSizeOption;
  enhancedContrast: boolean;
  reducedMotion: boolean;
  elderControls: boolean;
}

export const DEFAULT_ACCESSIBILITY_PREFERENCES: AccessibilityPreferences = {
  textSize: 'standard',
  enhancedContrast: false,
  reducedMotion: false,
  elderControls: false,
};
