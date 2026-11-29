// Capture de la visionneuse (le « jeu ») pour le juge : node tools/viewshot.cjs <url> <sortie.png>
// Playwright doit être installé (globalement ou dans le projet).
const { chromium } = require('playwright');
(async () => {
  const [url = 'http://localhost:4173/', out = 'out/viewer.png'] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1200, height: 900 } });
  p.on('pageerror', (e) => console.error('[page]', e.message));
  await p.goto(url);
  await p.waitForFunction(() => window.__ready === true, null, { timeout: 120000 });
  await p.waitForTimeout(1500);
  await p.screenshot({ path: out });
  await b.close();
})();
