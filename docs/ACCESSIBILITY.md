# RUKO — Accessibility Documentation

## 1. Design Target

RUKO targets **WCAG 2.2 AA** across all user-facing views, with enhanced touch-target sizing for elderly users.

> **Disclaimer:** Automated accessibility checks (Axe) do not constitute formal WCAG conformance or legal certification. Manual screen-reader testing with assistive technology users remains required prior to real-world deployment.

---

## 2. Elder-First Touch Targets & Typography

- Standard interactive controls maintain a minimum height of `44px` (`--touch-target-min`).
- When **Larger touch controls** (`data-elder-controls="true"`) is enabled, `--touch-target-min` increases to `52px`.
- `ElderActionButton` enforces a minimum height of `64px` with verb-first labels and supporting text.
- `VoiceActionButton` provides an `80px × 80px` circular target.

---

## 3. User-Controlled Preferences (`/settings/accessibility`)

Managed centrally by `AccessibilityProvider` (`src/features/accessibility/`) and persisted in `localStorage` (`ruko.accessibility.preferences.v1`):

1. **Text size:** `standard` (`1x`), `large` (`1.15x`), `extra-large` (`1.3x`) via `--font-scale` on `<html>`.
2. **Enhanced light contrast:** Strengthens text, border, and focus-ring contrast (`data-enhanced-contrast="true"`) while remaining strictly light-themed.
3. **Reduce motion:** Respects OS `prefers-reduced-motion: reduce` and allows explicit override (`data-reduced-motion="true"`).
4. **Larger touch controls:** Increases minimum control heights (`data-elder-controls="true"`).
5. **Reset:** Restores all defaults and clears stored preference state.

Corrupted or unavailable `localStorage` recovers gracefully to `DEFAULT_ACCESSIBILITY_PREFERENCES`.

---

## 4. Keyboard Navigation, Focus & Screen Readers

- `SkipLink` provides keyboard users immediate jump access to `#main-content`.
- `:focus-visible` renders a `3px` high-contrast focus ring (`--color-focus`).
- `Dialog` (Radix UI) traps focus while open, closes on `Escape`, blocks background interaction, and restores focus to the trigger element on close.
- `MobileMenu` moves focus to the close button on open, closes on `Escape`, and restores focus to the menu button.
- `LiveAnnouncement` provides `role="status"` (`aria-live="polite"`) and `role="alert"` (`aria-live="assertive"`) regions.
- Status and risk indicators always pair colour with text and icons.

---

## 5. Automated Verification Results (Module 01)

Verified using `@axe-core/playwright` (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`) against the Docker-hosted build at `http://localhost:3000`:
- `/` (Landing, Desktop EN): **0 violations**
- `/system` (System Diagnostics): **0 violations**
- `/settings/accessibility` (Default): **0 violations**
- `/settings/accessibility` (Extra Large + Enhanced Contrast): **0 violations**
- `/ui-preview` (Component Preview): **0 violations** (5 initial contrast issues in preview swatches and `ElderActionButton` supporting text opacity were identified and fixed).

### Remaining Manual Review Limitations
- Full NVDA/JAWS/TalkBack screen-reader walkthroughs across all 5 regional languages have not yet been conducted by native assistive-technology users.
