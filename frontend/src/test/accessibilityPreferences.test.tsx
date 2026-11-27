import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { loadAccessibilityPreferences } from '@/features/accessibility/storage/accessibilityStorage';
import { AccessibilitySettingsPage } from '@/features/accessibility/pages/AccessibilitySettingsPage';
import { DEFAULT_ACCESSIBILITY_PREFERENCES } from '@/features/accessibility/types/accessibility';

function renderSettings() {
  return render(
    <AccessibilityProvider>
      <MemoryRouter>
        <AccessibilitySettingsPage />
      </MemoryRouter>
    </AccessibilityProvider>,
  );
}

describe('Accessibility Preferences & Settings', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.removeAttribute('data-text-size');
    document.documentElement.removeAttribute('data-enhanced-contrast');
    document.documentElement.removeAttribute('data-reduced-motion');
    document.documentElement.removeAttribute('data-elder-controls');
  });

  it('recovers gracefully from invalid localStorage JSON', () => {
    window.localStorage.setItem('ruko.accessibility.preferences.v1', '{invalid-json');
    expect(loadAccessibilityPreferences()).toEqual(DEFAULT_ACCESSIBILITY_PREFERENCES);
  });

  it('handles unavailable localStorage without crashing', () => {
    const spy = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('SecurityError');
    });
    expect(loadAccessibilityPreferences()).toEqual(DEFAULT_ACCESSIBILITY_PREFERENCES);
    spy.mockRestore();
  });

  it('updates text size, contrast, motion, elder controls, persists, and resets', async () => {
    renderSettings();

    await userEvent.click(screen.getByRole('button', { name: 'Extra large' }));
    expect(document.documentElement.getAttribute('data-text-size')).toBe('extra-large');

    await userEvent.click(screen.getByRole('switch', { name: /Enhanced light contrast/i }));
    expect(document.documentElement.getAttribute('data-enhanced-contrast')).toBe('true');

    await userEvent.click(screen.getByRole('switch', { name: /Reduce motion/i }));
    expect(document.documentElement.getAttribute('data-reduced-motion')).toBe('true');

    await userEvent.click(screen.getByRole('switch', { name: /Larger touch controls/i }));
    expect(document.documentElement.getAttribute('data-elder-controls')).toBe('true');

    expect(loadAccessibilityPreferences()).toEqual({
      textSize: 'extra-large',
      enhancedContrast: true,
      reducedMotion: true,
      elderControls: true,
    });

    await userEvent.click(screen.getByRole('button', { name: /Reset to defaults/i }));
    expect(document.documentElement.getAttribute('data-text-size')).toBe('standard');
    expect(document.documentElement.getAttribute('data-enhanced-contrast')).toBe('false');
  });
});
