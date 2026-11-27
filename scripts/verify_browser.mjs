import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(
  path.resolve(process.cwd(), 'frontend/package.json'),
);
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const BASE_URL = process.argv[2] || 'http://localhost:3000';
const SCREENSHOT_DIR =
  process.argv[3] ||
  path.resolve(process.cwd(), 'artifacts-screenshots');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const CHROME_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const EDGE_PATH = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const executablePath = fs.existsSync(CHROME_PATH) ? CHROME_PATH : EDGE_PATH;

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
  const browser = await chromium.launch({
    executablePath,
    headless: true,
  });

  const axeReports = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();

    // 1. Desktop Landing (English)
    await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'Landing 1440px');
    axeReports.push(await runAxe(page, 'Landing (Desktop EN)'));
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '01-landing-desktop-en.png') });

    // Responsive width checks on Landing
    for (const width of [320, 360, 430, 768, 1024, 1920]) {
      await page.setViewportSize({ width, height: 800 });
      await checkOverflow(page, `Landing ${width}px`);
    }

    // 2. Mobile Landing (English)
    await page.setViewportSize({ width: 360, height: 800 });
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '02-landing-mobile-en.png') });

    // 3. Mobile Landing (Telugu)
    await page.getByRole('button', { name: 'తెలుగు' }).click();
    await page.waitForTimeout(200);
    await checkOverflow(page, 'Landing Mobile TE 360px');
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '03-landing-mobile-te.png') });

    // 4. Mobile Landing (Hindi)
    await page.getByRole('button', { name: 'हिंदी' }).click();
    await page.waitForTimeout(200);
    await checkOverflow(page, 'Landing Mobile HI 360px');
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '04-landing-mobile-hi.png') });

    // Reset back to English for remaining screenshots
    await page.getByRole('button', { name: 'English' }).click();
    await page.waitForTimeout(200);
    await page.setViewportSize({ width: 1440, height: 900 });

    // 5. System Diagnostics
    await page.goto(`${BASE_URL}/system`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'System 1440px');
    axeReports.push(await runAxe(page, 'System Diagnostics'));
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '05-system-diagnostics.png') });

    // 6. Accessibility Settings
    await page.goto(`${BASE_URL}/settings/accessibility`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'Accessibility 1440px');
    axeReports.push(await runAxe(page, 'Accessibility Settings'));
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '06-accessibility-settings.png') });

    // 7. Large-text mode
    await page.getByRole('button', { name: 'Extra large' }).click();
    await page.waitForTimeout(150);
    await checkOverflow(page, 'Accessibility Extra-large 1440px');
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '07-accessibility-large-text.png') });

    // 8. Enhanced-contrast light mode
    await page.getByRole('switch', { name: /Enhanced light contrast/i }).click();
    await page.waitForTimeout(150);
    axeReports.push(await runAxe(page, 'Accessibility Enhanced Contrast + Extra Large'));
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '08-accessibility-high-contrast.png') });

    // Reset preferences cleanly
    await page.getByRole('button', { name: /Reset to defaults/i }).click();

    // 9. Component Preview
    await page.goto(`${BASE_URL}/ui-preview`, { waitUntil: 'networkidle' });
    await checkOverflow(page, 'UI Preview 1440px');
    axeReports.push(await runAxe(page, 'UI Preview'));
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '09-ui-preview.png') });

    // 10 & 11. Elder & Guardian Layout Previews
    const elderSection = page.getByRole('heading', { name: 'Elder Layout Preview', exact: true });
    await elderSection.scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '10-elder-layout-preview.png') });

    const guardianSection = page.getByRole('heading', { name: 'Guardian Layout Preview', exact: true });
    await guardianSection.scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '11-guardian-layout-preview.png') });

    console.log(JSON.stringify({ status: 'ok', axeReports }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
