import { useContext } from 'react';
import {
  AccessibilityContext,
  type AccessibilityContextValue,
} from '../context/accessibilityContextInstance';

export function useAccessibilityPreferences(): AccessibilityContextValue {
  const ctx = useContext(AccessibilityContext);
  if (!ctx) {
    throw new Error(
      'useAccessibilityPreferences must be used within an AccessibilityProvider.',
    );
  }
  return ctx;
}
