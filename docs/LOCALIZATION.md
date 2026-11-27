# RUKO — Localization Documentation

## 1. Supported Interface Locales

| Language | Locale Code | Native Label | Script Font |
|---|---|---|---|
| English | `en-IN` | English | Inter / Manrope |
| Hindi | `hi-IN` | हिंदी | Noto Sans Devanagari |
| Telugu | `te-IN` | తెలుగు | Noto Sans Telugu |
| Tamil | `ta-IN` | தமிழ் | Noto Sans Tamil |
| Bengali | `bn-IN` | বাংলা | Noto Sans Bengali |

> **Important boundary:** Interface localization in Module 01 translates UI labels and copy only. Speech recognition (`speech_to_text`) and spoken intervention (`spoken_intervention`) for these languages are planned for Modules 04 and 06 and are not yet operational.

---

## 2. Structure & Namespaces (`src/i18n/`)

Each locale has 5 modular JSON files under `src/i18n/locales/<locale>/`:
- `common.json` — brand name, shared actions, capability status labels, generic errors.
- `navigation.json` — header links, mobile menu labels, skip link, footer.
- `landing.json` — hero, problem, planned workflow, personas, language section, status summary.
- `system.json` — system diagnostics headings and field labels.
- `accessibility.json` — accessibility settings controls and live preview copy.

---

## 3. Language Selection, Persistence & Fallback

- **Selector:** `LanguageSelector` displays native script names without country flags, preserves the current route on change, updates `<html lang="...">`, and triggers regional font prioritization in `typography.css`.
- **Persistence:** Saved in `localStorage` under `ruko.ui.locale.v1`. Invalid or unsupported stored values recover to `en-IN`.
- **Fallback:** `i18next` is configured with `fallbackLng: 'en-IN'`. Missing keys fall back to English without crashing or exposing raw key names.

---

## 4. Validation & Native-Speaker Review Limitation

- Automated test `src/test/localization.test.tsx` verifies that every supported locale (`en-IN`, `hi-IN`, `te-IN`, `ta-IN`, `bn-IN`) contains all 5 namespaces and all recursive keys matching `en-IN`.
- **Safety terminology guideline:** Copy uses cautious phrasing (e.g., *"This conversation may be unsafe"* rather than accusing callers of being criminals).
- **Review limitation:** Regional-language translations (`hi-IN`, `te-IN`, `ta-IN`, `bn-IN`) require formal native-speaker and domain-expert review prior to real-world safety-critical deployment.
