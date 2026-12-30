const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');

(async () => {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const response = await page.goto(process.env.PROBE_URL, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    fs.mkdirSync(process.env.PROBE_OUTPUT, { recursive: true });
    await page.screenshot({ path: path.join(process.env.PROBE_OUTPUT, 'desktop.png'), fullPage: true });
    await page.screenshot({ path: path.join(process.env.PROBE_OUTPUT, 'desktop-top.png') });
    const result = await page.evaluate(() => ({
      url: location.href, title: document.title,
      h1: document.querySelector('h1')?.innerText,
      description: document.querySelector('meta[name="description"]')?.content,
      tableCount: document.querySelectorAll('article table').length,
    }));
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: path.join(process.env.PROBE_OUTPUT, 'mobile-top.png') });
    console.log(JSON.stringify({ ...result, status: response.status(), errors }));
    if (response.status() !== 200 || !result.h1 || errors.length) process.exitCode = 1;
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
