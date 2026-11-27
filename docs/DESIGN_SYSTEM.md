# RUKO — Design System

## 1. Brand Personality & Light-Theme Enforcement

RUKO (`ruko.`) is a consumer digital-safety product designed to feel calm, trustworthy, approachable, and clear — never intimidating or hacker-themed.

- **Light-theme only:** `color-scheme: light` is enforced in `src/styles/tokens.css` and `src/styles/globals.css`. No dark mode or theme toggle exists.
- **No decorative AI tropes:** No black backgrounds, neon gradients, excessive glassmorphism, or fabricated telemetry.

---

## 2. Logo Assets

Implemented in `src/components/brand/`:
- `RukoSymbol.tsx`: Geometric shield + 3-bar voice waveform SVG (`brand`, `monochrome`, `inverse` variants).
- `RukoLogo.tsx`: Full `ruko.` wordmark lockup (`sm`, `md`, `lg`).
- `public/favicon.svg`: Matching shield-waveform SVG favicon.

---

## 3. Colour Tokens (`src/styles/tokens.css`)

| Token | Value | Purpose |
|---|---|---|
| `--color-primary` | `#087F6D` | Primary actions, active accents |
| `--color-primary-hover` | `#066B5C` | Primary hover state |
| `--color-primary-strong` | `#124C43` | Brand wordmark, high-emphasis teal |
| `--color-primary-soft` | `#E8F5F1` | Subtle teal surface |
| `--color-background` | `#F8FAFC` | Application canvas |
| `--color-surface` | `#FFFFFF` | Cards, headers, modals |
| `--color-surface-muted` | `#F1F5F9` | Muted panels, disabled backgrounds |
| `--color-text-primary` | `#172B36` | Primary headings & body |
| `--color-text-secondary` | `#526471` | Secondary body & descriptions |
| `--color-text-muted` | `#64748B` | Captions & metadata |
| `--color-border` | `#E2E8F0` | Standard hairline borders |
| `--color-success` | `#15803D` | Available / safe status |
| `--color-warning` | `#B45309` | Prototype / caution notices |
| `--color-danger` | `#DC2626` | Errors / urgent safety actions |
| `--color-info` | `#1D4ED8` | Informational notices |

---

## 4. Typography & Self-Hosted Fonts (`src/styles/typography.css`)

All fonts are self-hosted via `@fontsource/*` packages (zero runtime Google Fonts requests):
- **Headings / Brand:** `Manrope` (600, 700, 800)
- **UI / Body:** `Inter` (400, 500, 600, 700)
- **Hindi:** `Noto Sans Devanagari` (400, 600, 700)
- **Telugu:** `Noto Sans Telugu` (400, 600, 700)
- **Tamil:** `Noto Sans Tamil` (400, 600, 700)
- **Bengali:** `Noto Sans Bengali` (400, 600, 700)

Typography scales via `--font-scale` (`1`, `1.15`, `1.3`) controlled by user accessibility preferences.

---

## 5. Spacing, Shape & Elevation

- **Spacing:** 4px base increment (`--space-1` = 4px through `--space-20` = 80px).
- **Border radii:** `--radius-sm` (8px), `--radius-md` (10px), `--radius-lg` (14px), `--radius-xl` (20px).
- **Elevation:** Border-first (`--color-border`) with subtle shadows (`--shadow-xs`, `--shadow-sm`, `--shadow-md`).

---

## 6. Component Inventory

- **UI Primitives (`src/components/ui/`):** `Button`, `IconButton`, `Card`, `Badge`, `Input`, `Select`, `Checkbox`, `Switch`, `Dialog` (Radix UI), `Tooltip`, `Alert`, `Skeleton`, `Spinner`, `Separator`.
- **Feedback (`src/components/feedback/`):** `ErrorBoundary`, `ErrorState`, `EmptyState`, `FeatureAvailabilityNotice`.
- **Safety Presentation (`src/components/safety/`):** `StatusIndicator`, `RiskIndicator`, `VoiceActionButton`, `VoiceStatusDisplay`, `SafetyInstructionCard`.
- **Elder Accessibility (`src/components/accessibility/`):** `ElderActionButton`, `ElderStatusPanel`, `LargeActionTile`, `LiveAnnouncement`.
- **Layouts & Navigation (`src/components/layout/`, `src/components/navigation/`):** `PublicLayout`, `ElderLayout`, `GuardianLayout`, `Header`, `Footer`, `MobileMenu`, `GuardianSidebar`, `LanguageSelector`, `SkipLink`.

Future modules (02–11) must import from these shared layers rather than creating one-off styles or duplicate controls.
