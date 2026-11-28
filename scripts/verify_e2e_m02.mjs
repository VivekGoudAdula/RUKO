/**
 * RUKO Module 02 — Multi-context Playwright E2E + Axe accessibility verification.
 *
 * Tests the full Elder + Guardian lifecycle in two isolated browser contexts
 * (separate HttpOnly cookie jars) against a live RUKO server.
 *
 * Usage:
 *   NODE_PATH=./frontend/node_modules node scripts/verify_e2e_m02.mjs [BASE_URL]
 */

import { createRequire } from 'node:module';

const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const BASE_URL = process.argv[2] ?? 'http://127.0.0.1:3000';
const RUN_ID = Date.now().toString(36);
const ELDER_USER = `asha_${RUN_ID}`;
const GUARDIAN_USER = `meera_${RUN_ID}`;
const PASSPHRASE = 'mango river lotus bridge';

function assert(condition, message) {
  if (!condition) {
    throw new Error(`Assertion failed: ${message}`);
  }
}

async function runAxe(page, label) {
  const results = await new AxeBuilder({ page }).analyze();
  if (results.violations.length > 0) {
    const htmlPreview = await page.evaluate(() => document.body.innerHTML.slice(0, 600));
    const summary = results.violations
      .map((v) => `${v.id} (${v.impact}): ${v.description}`)
      .join('\n');
    throw new Error(`Axe violations on ${label}:\n${summary}\nDOM: ${htmlPreview}`);
  }
  console.log(`  ✓ [AXE] ${label} — 0 violations`);
}

async function launchBrowser() {
  for (const opts of [
    { headless: true },
    { headless: true, channel: 'chrome' },
    { headless: true, channel: 'msedge' },
  ]) {
    try {
      return await chromium.launch(opts);
    } catch {
      // Try next installed browser channel.
    }
  }
  throw new Error('No Chromium/Chrome/Edge browser executable available.');
}

async function main() {
  console.log(`\nRUKO Module 02 E2E Verification — ${BASE_URL}`);
  const browser = await launchBrowser();

  const elderContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const guardianContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });

  const elderPage = await elderContext.newPage();
  const guardianPage = await guardianContext.newPage();

  try {
    // 1. Scan /login and /register
    await elderPage.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' });
    await runAxe(elderPage, '/login');

    await elderPage.goto(`${BASE_URL}/register`, { waitUntil: 'networkidle' });
    await runAxe(elderPage, '/register');

    // 2. Register Elder
    await elderPage.getByLabel(/Full name/i).fill('Asha Devi');
    await elderPage.getByLabel(/Username/i).fill(ELDER_USER);
    await elderPage.getByLabel(/Passphrase/i).fill(PASSPHRASE);
    await elderPage.getByRole('button', { name: /Create account/i }).click();
    await elderPage.waitForURL('**/protect');
    await elderPage.getByRole('heading', { level: 1, name: /Welcome/i }).waitFor();
    await runAxe(elderPage, '/protect (elder)');
    console.log('  ✓ [E2E] Elder registered and landed on /protect');

    // Verify no tokens in localStorage/sessionStorage
    const elderStorage = await elderPage.evaluate(() => ({
      local: Object.keys(localStorage),
      session: Object.keys(sessionStorage),
    }));
    assert(!elderStorage.local.some((k) => k.includes('token')), 'No auth tokens in localStorage');
    assert(!elderStorage.session.some((k) => k.includes('token')), 'No auth tokens in sessionStorage');

    // 3. Elder generates pairing code
    await elderPage.goto(`${BASE_URL}/protect/family`, { waitUntil: 'networkidle' });
    await elderPage.getByRole('button', { name: /Generate pairing code/i }).click();
    const codeLocator = elderPage.getByTestId('pairing-invite-code');
    await codeLocator.waitFor();
    const pairingCode = (await codeLocator.textContent())?.trim() ?? '';
    assert(/^[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(pairingCode), `Expected XXXX-XXXX code, got ${pairingCode}`);
    console.log(`  ✓ [E2E] Elder generated pairing code ${pairingCode}`);

    // 4. Register Guardian in separate context
    await guardianPage.goto(`${BASE_URL}/register`, { waitUntil: 'networkidle' });
    await guardianPage.getByRole('button', { name: /Protect someone I care about/i }).click();
    await guardianPage.getByLabel(/Full name/i).fill('Meera Nair');
    await guardianPage.getByLabel(/Username/i).fill(GUARDIAN_USER);
    await guardianPage.getByLabel(/Passphrase/i).fill(PASSPHRASE);
    await guardianPage.getByRole('button', { name: /Create account/i }).click();
    await guardianPage.waitForURL('**/guardian');
    await guardianPage.getByRole('heading', { level: 1, name: /Guardian dashboard/i }).waitFor();
    await runAxe(guardianPage, '/guardian');
    console.log('  ✓ [E2E] Guardian registered and landed on /guardian');

    // 5. Guardian redeems pairing code
    await guardianPage.goto(`${BASE_URL}/guardian/connect`, { waitUntil: 'networkidle' });
    await guardianPage.getByLabel(/Pairing code/i).fill(pairingCode);
    await guardianPage.getByRole('button', { name: /Submit pairing code/i }).click();
    await guardianPage.getByRole('status').waitFor();
    console.log('  ✓ [E2E] Guardian submitted pairing code (pending approval)');

    // 6. Elder approves Guardian
    await elderPage.reload({ waitUntil: 'networkidle' });
    await elderPage.getByRole('button', { name: /Approve guardian/i }).click();
    await elderPage.getByText('Active', { exact: true }).waitFor();
    console.log('  ✓ [E2E] Elder approved guardian link');

    // 7. Elder adds Trusted Contact & verifies masked display
    await elderPage.goto(`${BASE_URL}/protect/contacts`, { waitUntil: 'networkidle' });
    await elderPage.getByLabel(/Contact name/i).fill('Meera');
    await elderPage.getByLabel(/Relationship/i).fill('Daughter');
    await elderPage.getByLabel(/Phone number/i).fill('9876543210');
    await elderPage.getByRole('button', { name: /Save trusted contact/i }).click();
    await elderPage.getByText('••••••3210').waitFor();
    console.log('  ✓ [E2E] Elder added trusted contact with masked phone ••••••3210');

    // 8. Elder grants protection_monitoring consent
    await elderPage.goto(`${BASE_URL}/settings/privacy`, { waitUntil: 'networkidle' });
    await runAxe(elderPage, '/settings/privacy');
    const consentSwitch = elderPage.getByRole('switch', {
      name: /Protection session monitoring readiness/i,
    });
    assert((await consentSwitch.getAttribute('aria-checked')) === 'false', 'Consent starts off');
    await consentSwitch.click();
    await elderPage.waitForFunction(() => {
      const sw = document.querySelector('[role="switch"]');
      return sw?.getAttribute('aria-checked') === 'true';
    });
    console.log('  ✓ [E2E] Elder granted protection_monitoring consent');

    // 9. Elder creates protection session and marks it ready
    await elderPage.goto(`${BASE_URL}/protect`, { waitUntil: 'networkidle' });
    await elderPage.getByRole('button', { name: /Prepare protection session/i }).click();
    await elderPage.waitForURL('**/protect/sessions/**');
    await elderPage.getByRole('button', { name: /Mark session ready/i }).click();
    await elderPage.getByText('Ready', { exact: true }).waitFor();
    console.log('  ✓ [E2E] Elder created and readied protection session');

    // 10. Guardian sees session and joins it
    await guardianPage.goto(`${BASE_URL}/guardian`, { waitUntil: 'networkidle' });
    await guardianPage.getByRole('link', { name: /Open session/i }).first().click();
    await guardianPage.waitForURL('**/protect/sessions/**');
    await guardianPage.getByRole('button', { name: /Join session/i }).click();
    await guardianPage.getByRole('button', { name: /Leave session/i }).waitFor();
    console.log('  ✓ [E2E] Guardian joined authorized protection session');

    // 11. Reload persistence check
    await elderPage.goto(`${BASE_URL}/protect`, { waitUntil: 'networkidle' });
    await elderPage.getByRole('heading', { level: 1, name: /Asha Devi/i }).waitFor();
    console.log('  ✓ [E2E] Session cookie and state persisted across page reload');

    console.log('\nAll Module 02 E2E & Axe checks PASSED.');
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
