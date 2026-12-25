import { chromium } from 'playwright';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 1380 }, deviceScaleFactor: 1.5 });
for (const theme of ['light', 'dark']) {
  await page.goto(`http://localhost:3000/d/pm25?theme=${theme}&kiosk`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(6000); // map tiles
  await page.screenshot({ path: `${theme}.png` });
}
await browser.close();
