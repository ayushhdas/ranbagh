// CI boot smoke: load the built game headlessly (SwiftShader), require a clean boot.
// Exits 0 only if the game becomes ready with no error screen and no page/console errors.
// Full behaviour suites (t12self, daysim, paths, flow, workflow) still run locally pre-release.
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
let errs = 0, ready = false, errTxt = '';
try {
  const s = await serve([['/', 'dist/']], 8200), b = await launch();
  const p = await b.newPage({viewport: {width: 640, height: 400}});
  p.on('pageerror', e => {errs++; console.log('[pageerror]', e.message.slice(0, 300))});
  p.on('console', m => {if (m.type() === 'error' && !m.text().includes('favicon')) {errs++; console.log('[console]', m.text().slice(0, 300))}});
  await p.goto('http://127.0.0.1:8200/index.html?manual&out=320x200&scale=.5');
  ready = await p.waitForFunction('window.__g && __g.ready', null, {timeout: 180000, polling: 500}).then(() => true).catch(() => false);
  errTxt = await p.evaluate(() => document.querySelector('.err')?.textContent || '').catch(() => '');
  await b.close(); s.close();
} catch (e) {console.log('[fatal]', (e.stack || e.message).slice(0, 500))}
const pass = ready && !errTxt && !errs;
console.log(pass ? 'CI SMOKE PASS' : 'CI SMOKE FAIL', 'ready:', ready, 'errors:', errs, ('err: ' + errTxt).slice(0, 300));
process.exit(pass ? 0 : 1);
