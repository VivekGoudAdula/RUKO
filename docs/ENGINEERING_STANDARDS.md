# RUKO — Engineering Standards

All contributors and future implementation agents must follow these standards without exception.

---

## 1. Modular File Organization

- Backend: organized by domain and responsibility (`api/`, `core/`, `services/`, `schemas/`, `utils/`).
- Frontend: organized by feature and shared layer (`features/`, `components/`, `services/`, `hooks/`, `types/`, `config/`).
- No flat `everything.py` or `utils.ts` dumping grounds.
- No business logic in route handlers or UI components.

---

## 2. File Size Limits

| Limit | Lines | Action |
|-------|-------|--------|
| Preferred | < 300 | Ideal |
| Maximum | 500 | Hard limit |
| Violation | > 500 | Must split before merge |

**Exempt from this rule:** Generated files, lockfiles, compiled assets, type-generated files.

Run `python scripts/check_file_sizes.py` before every merge.

---

## 3. Type Safety

- Python: type hints required on all function signatures. Use `from __future__ import annotations`.
- TypeScript: strict mode enabled. `noImplicitAny`, `strictNullChecks`, `exactOptionalPropertyTypes`.
- Do not use `any` as a shortcut in TypeScript.
- Do not use `# type: ignore` without an explanatory comment.

---

## 4. Naming Conventions

| Context | Convention |
|---------|-----------|
| Python functions, variables | `snake_case` |
| Python classes | `PascalCase` |
| TypeScript variables, functions | `camelCase` |
| TypeScript types, interfaces, components | `PascalCase` |
| JSON API fields | `snake_case` |
| Capability IDs | `snake_case`, never renamed after publication |
| Error codes | `SCREAMING_SNAKE_CASE`, never renamed |
| CSS custom properties | `--kebab-case` |

---

## 5. Dependency Discipline

- Do not add a dependency unless it is actively used.
- Do not install heavy ML dependencies (Whisper, Torch, etc.) until the module that uses them.
- Pin versions explicitly in `requirements.txt` and `package.json`.
- Commit lockfiles (`package-lock.json`).
- Justify each new dependency in the build log.

---

## 6. API Conventions

See `docs/API_CONVENTIONS.md`.

Short summary:
- All API routes use the `/api` prefix.
- All errors use the standard `{ "error": { "code", "message", "details", "request_id" } }` envelope.
- All timestamps are timezone-aware UTC ISO 8601.
- JSON fields use `snake_case`.
- Never return stack traces to clients.

---

## 7. Light Theme Only

RUKO is a light-theme-only application. Do not implement:
- Dark mode.
- Dark-theme switches.
- Dark application backgrounds.
- Generic purple AI gradients.
- Excessive glassmorphism.
- Decorative cybersecurity hacker interfaces.
- Fake dashboards with fabricated metrics.

Color tokens are defined in `src/styles/globals.css`. Do not introduce new colors without updating the token system.

---

## 8. Security Standards

- Never commit real credentials. Use `.env.example` for documentation.
- Never expose server-side secrets to the frontend.
- Never include sensitive environment values in health responses.
- Never log: audio, transcripts, API keys, auth tokens, raw phone numbers.
- Never silently report a capability as available when it is not.
- Use narrowly scoped CORS settings.
- Run as a non-root user in Docker.
- Validate and sanitize externally supplied header values before logging.

---

## 9. Test Requirements

All tests must pass without:
- Internet access.
- Secret keys.
- External databases.
- AI model downloads.
- Paid services.

Tests must be behaviour-oriented. Avoid snapshot-only tests.

Coverage targets are aspirational, not mandated. Do not write meaningless tests to hit a number.

---

## 10. Documentation Requirements

Every module must update:
- `docs/BUILD_LOG.md` — decisions, files, dependencies, verification results.
- `docs/STATUS.md` — accurate project-level implementation summary.
- `docs/MODULE_ROADMAP.md` — module status update.

---

## 11. No Fabricated Functionality

Do not:
- Implement fake route handlers that return hardcoded success for unimplemented features.
- Display metrics, accuracy numbers or user counts that are not real.
- Mark a capability `available` before it is genuinely implemented.
- Claim a test passed if it was not executed.
- Document a limitation as resolved if it is still present.

---

## 12. No Unnecessary Rewrites

Before rewriting a completed module:
1. Confirm the existing implementation is actually broken.
2. Document the reason for the rewrite in the build log.
3. Preserve all tests from the previous implementation.
4. Get external review before proceeding.

This rule exists because every rewrite risks introducing regressions in already-verified modules.
