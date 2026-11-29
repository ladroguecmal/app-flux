// Le juge ne reçoit que des images : ce script les produit.
// Usage : node scripts/shots.mjs [url-de-base] [dossier] vue1 vue2 ...
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
// Playwright installé globalement ou dans le projet
const { chromium } = require('playwright');
import { mkdirSync } from 'node:fs';

const [base = 'http://localhost:4173/', out = 'shots', ...views] = process.argv.slice(2);
const list = views.length ? views : ['photo'];
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1 });
page.on('console', (m) => m.type() === 'error' && console.error('[page]', m.text()));
page.on('pageerror', (e) => console.error('[page]', e.message));
for (const v of list) {
  const url = base + (base.includes('?') ? '&' : '?') + v;
  await page.goto(url);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 120000 });
  await page.waitForTimeout(1500);
  const name = v.replace(/[^a-z0-9]+/gi, '_');
  await page.screenshot({ path: `${out}/${name}.png` });
  console.log('ok', name);
}
await browser.close();
