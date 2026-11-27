import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactElement,
  type ReactNode,
} from 'react';
import {
  DEFAULT_ACCESSIBILITY_PREFERENCES,
  type AccessibilityPreferences,
  type TextSizeOption,
} from '../types/accessibility';
import {
  clearAccessibilityPreferences,
  loadAccessibilityPreferences,
  saveAccessibilityPreferences,
} from '../storage/accessibilityStorage';
import {
  AccessibilityContext,
  type AccessibilityContextValue,
} from './accessibilityContextInstance';

function applyDocumentAttributes(prefs: AccessibilityPreferences): void {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  root.setAttribute('data-text-size', prefs.textSize);
  root.setAttribute('data-enhanced-contrast', String(prefs.enhancedContrast));
  root.setAttribute('data-reduced-motion', String(prefs.reducedMotion));
  root.setAttribute('data-elder-controls', String(prefs.elderControls));
}

export function AccessibilityProvider({ children }: { children: ReactNode }): ReactElement {
  const [preferences, setPreferences] = useState<AccessibilityPreferences>(() =>
    loadAccessibilityPreferences(),
  );

  useEffect(() => {
    applyDocumentAttributes(preferences);
    saveAccessibilityPreferences(preferences);
  }, [preferences]);

  const setTextSize = useCallback((textSize: TextSizeOption) => {
    setPreferences((prev) => ({ ...prev, textSize }));
  }, []);

  const setEnhancedContrast = useCallback((enhancedContrast: boolean) => {
    setPreferences((prev) => ({ ...prev, enhancedContrast }));
  }, []);

  const setReducedMotion = useCallback((reducedMotion: boolean) => {
    setPreferences((prev) => ({ ...prev, reducedMotion }));
  }, []);

  const setElderControls = useCallback((elderControls: boolean) => {
    setPreferences((prev) => ({ ...prev, elderControls }));
  }, []);

  const resetPreferences = useCallback(() => {
    clearAccessibilityPreferences();
    setPreferences(DEFAULT_ACCESSIBILITY_PREFERENCES);
  }, []);

  const value = useMemo<AccessibilityContextValue>(
    () => ({
      preferences,
      setTextSize,
      setEnhancedContrast,
      setReducedMotion,
      setElderControls,
      resetPreferences,
    }),
    [
      preferences,
      setTextSize,
      setEnhancedContrast,
      setReducedMotion,
      setElderControls,
      resetPreferences,
    ],
  );

  return (
    <AccessibilityContext.Provider value={value}>
      {children}
    </AccessibilityContext.Provider>
  );
}
