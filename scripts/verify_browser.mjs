#!/usr/bin/env node
/**
 * RUKO — Portable Browser, Responsive, and Axe Accessibility Verification
 *
 * Usage:
 *   node scripts/verify_browser.mjs [BASE_URL] [SCREENSHOT_DIR]
 *   node scripts/verify_browser.mjs --url http://localhost:3000 --out ./artifacts-screenshots --browser-path /path/to/chrome
 *
 * Environment variables:
 *   RUKO_BASE_URL           Target URL (default: http://localhost:3000)
 *   RUKO_SCREENSHOT_DIR     Output directory for screenshots (default: ./artifacts-screenshots)
 *   RUKO_BROWSER_EXECUTABLE Optional explicit browser executable path
 */

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(
  path.resolve(process.cwd(), 'frontend/package.json'),
);
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

function parseArgs(argv) {
  const positional = [];
  let url = process.env.RUKO_BASE_URL || '';
  let outDir = process.env.RUKO_SCREENSHOT_DIR || '';
  let browserPath = process.env.RUKO_BROWSER_EXECUTABLE || '';

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--url' && argv[i + 1]) {
      url = argv[++i];
    } else if (arg === '--out' && argv[i + 1]) {
      outDir = argv[++i];
    } else if (arg === '--browser-path' && argv[i + 1]) {
      browserPath = argv[++i];
    } else if (!arg.startsWith('--')) {
      positional.push(arg);
    }
  }

  return {
    baseUrl: (url || positional[0] || 'http://localhost:3000').replace(/\/+$/, ''),
    screenshotDir: path.resolve(
      process.cwd(),
      outDir || positional[1] || 'artifacts-screenshots',
    ),
    explicitBrowserPath: browserPath || undefined,
  };
}

function findSystemBrowserFallback() {
  const candidates = [
    process.env.CHROME_BIN,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ].filter(Boolean);

  return candidates.find((candidate) => fs.existsSync(candidate));
}

async function launchBrowser(explicitPath) {
  if (explicitPath) {
    if (!fs.existsSync(explicitPath)) {
      throw new Error(`Configured browser executable not found: ${explicitPath}`);
    }
    return chromium.launch({ executablePath: explicitPath, headless: true });
  }

  // 1. Prefer Playwright-managed Chromium when installed.
  try {
    return await chromium.launch({ headless: true });
  } catch (err) {
    // 2. Fall back to a detected system Chrome/Edge/Chromium binary if available.
    const fallback = findSystemBrowserFallback();
    if (fallback) {
      return chromium.launch({ executablePath: fallback, headless: true });
    }
    const reason = err instanceof Error ? err.message : String(err);
    throw new Error(
      `No compatible browser found (${reason}).\n` +
        'Install Playwright Chromium with: cd frontend && npx playwright install chromium\n' +
        'Or pass --browser-path / set RUKO_BROWSER_EXECUTABLE.',
    );
  }
}

async function checkOverflow(page, label) {
  const { scrollWidth, innerWidth } = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }));
  if (scrollWidth > innerWidth) {
    throw new Error(`Horizontal overflow at ${label}: scrollWidth=${scrollWidth} > innerWidth=${innerWidth}`);
  }
}

async function runAxe(page, label) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  return {
    label,
    violations: results.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      description: v.description,
      nodes: v.nodes.length,
    })),
  };
}

async function main() {
  const { baseUrl, screenshotDir, explicitBrowserPath } = parseArgs(process.argv.slice(2));
  fs.mkdirSync(screenshotDir, { recursive: true });

  const browser = await launchBrowser(explicitBrowserPath);
  const axeReports = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();

    // 1. Desktop Landing (English)
    await page.goto(`${baseUrl}/`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'Landing 1440px');
    axeReports.push(await runAxe(page, 'Landing (Desktop EN)'));
    await page.screenshot({ path: path.join(screenshotDir, '01-landing-desktop-en.png') });

    // Responsive width checks on Landing
    for (const width of [320, 360, 430, 768, 1024, 1920]) {
      await page.setViewportSize({ width, height: 800 });
      await checkOverflow(page, `Landing ${width}px`);
    }

    // 2. Mobile Landing (English)
    await page.setViewportSize({ width: 360, height: 800 });
    await page.screenshot({ path: path.join(screenshotDir, '02-landing-mobile-en.png') });

    // 3. Mobile Landing (Telugu)
    await page.getByRole('button', { name: 'తెలుగు' }).click();
    await page.waitForTimeout(200);
    await checkOverflow(page, 'Landing Mobile TE 360px');
    await page.screenshot({ path: path.join(screenshotDir, '03-landing-mobile-te.png') });

    // 4. Mobile Landing (Hindi)
    await page.getByRole('button', { name: 'हिंदी' }).click();
    await page.waitForTimeout(200);
    await checkOverflow(page, 'Landing Mobile HI 360px');
    await page.screenshot({ path: path.join(screenshotDir, '04-landing-mobile-hi.png') });

    // Reset back to English for remaining screenshots
    await page.getByRole('button', { name: 'English' }).click();
    await page.waitForTimeout(200);
    await page.setViewportSize({ width: 1440, height: 900 });

    // 5. System Diagnostics
    await page.goto(`${baseUrl}/system`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'System 1440px');
    axeReports.push(await runAxe(page, 'System Diagnostics'));
    await page.screenshot({ path: path.join(screenshotDir, '05-system-diagnostics.png') });

    // 6. Accessibility Settings
    await page.goto(`${baseUrl}/settings/accessibility`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'Accessibility 1440px');
    axeReports.push(await runAxe(page, 'Accessibility Settings'));
    await page.screenshot({ path: path.join(screenshotDir, '06-accessibility-settings.png') });

    // 7. Large-text mode
    await page.getByRole('button', { name: 'Extra large' }).click();
    await page.waitForTimeout(150);
    await checkOverflow(page, 'Accessibility Extra-large 1440px');
    await page.screenshot({ path: path.join(screenshotDir, '07-accessibility-large-text.png') });

    // 8. Enhanced-contrast light mode
    await page.getByRole('switch', { name: /Enhanced light contrast/i }).click();
    await page.waitForTimeout(150);
    axeReports.push(await runAxe(page, 'Accessibility Enhanced Contrast + Extra Large'));
    await page.screenshot({ path: path.join(screenshotDir, '08-accessibility-high-contrast.png') });

    // Reset preferences cleanly
    await page.getByRole('button', { name: /Reset to defaults/i }).click();

    // 9. Component Preview
    await page.goto(`${baseUrl}/ui-preview`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'UI Preview 1440px');
    axeReports.push(await runAxe(page, 'UI Preview'));
    await page.screenshot({ path: path.join(screenshotDir, '09-ui-preview.png') });

    // 10 & 11. Elder & Guardian Layout Previews
    const elderHeading = page.getByRole('heading', { name: 'Elder Layout Preview', exact: true });
    await elderHeading.scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(screenshotDir, '10-elder-layout-preview.png') });

    const guardianHeading = page.getByRole('heading', { name: 'Guardian Layout Preview', exact: true });
    await guardianHeading.scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(screenshotDir, '11-guardian-layout-preview.png') });

    const totalViolations = axeReports.reduce((sum, r) => sum + r.violations.length, 0);
    console.log(JSON.stringify({ status: 'ok', screenshotDir, totalViolations, axeReports }, null, 2));
    if (totalViolations > 0) {
      process.exitCode = 1;
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
