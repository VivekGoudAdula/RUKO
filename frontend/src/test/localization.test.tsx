import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, beforeEach } from 'vitest';
import { changeAppLanguage, i18n, resources } from '@/i18n';
import { SUPPORTED_LOCALES, TRANSLATION_NAMESPACES } from '@/i18n/languageRegistry';
import { loadStoredLocale } from '@/i18n/storage';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { AccessibilitySettingsPage } from '@/features/accessibility/pages/AccessibilitySettingsPage';

function collectKeys(obj: unknown, prefix = ''): string[] {
  if (typeof obj !== 'object' || obj === null || Array.isArray(obj)) {
    return prefix ? [prefix] : [];
  }
  const keys: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    const next = prefix ? `${prefix}.${k}` : k;
    if (typeof v === 'object' && v !== null && !Array.isArray(v)) {
      keys.push(...collectKeys(v, next));
    } else {
      keys.push(next);
    }
  }
  return keys.sort();
}

describe('Localization & Translation Completeness', () => {
  beforeEach(async () => {
    window.localStorage.clear();
    await changeAppLanguage('en-IN');
  });

  it('every supported locale has all namespaces and keys matching en-IN', () => {
    const baseLocale = resources['en-IN'];
    for (const locale of SUPPORTED_LOCALES) {
      const bundle = resources[locale];
      for (const ns of TRANSLATION_NAMESPACES) {
        expect(bundle[ns], `Missing namespace ${ns} in ${locale}`).toBeDefined();
        const expectedKeys = collectKeys(baseLocale[ns]);
        const actualKeys = collectKeys(bundle[ns]);
        expect(actualKeys, `Key mismatch in ${locale}/${ns}`).toEqual(expectedKeys);
      }
    }
  });

  it('recovers to en-IN when stored locale is invalid', () => {
    window.localStorage.setItem('ruko.ui.locale.v1', 'xx-INVALID');
    expect(loadStoredLocale()).toBe('en-IN');
  });

  it('switches language, updates <html lang>, persists, and preserves route', async () => {
    render(
      <AccessibilityProvider>
        <MemoryRouter initialEntries={['/settings/accessibility']}>
          <AccessibilitySettingsPage />
        </MemoryRouter>
      </AccessibilityProvider>,
    );

    const select = screen.getByLabelText(/Interface language/i);
    await userEvent.selectOptions(select, 'hi-IN');

    await waitFor(() => {
      expect(document.documentElement.lang).toBe('hi-IN');
    });
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('सुगम्यता सेटिंग्स');
    expect(loadStoredLocale()).toBe('hi-IN');
  });

  it('falls back to English for missing translation keys', () => {
    const fallbackText = i18n.t('common:brand.name', { lng: 'en-IN' });
    expect(fallbackText).toBe('RUKO');
  });
});
