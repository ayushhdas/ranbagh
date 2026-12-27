// Runs the in-game Device check (Settings -> Device check) on desktop headless and captures the report.
// node tools/t12self.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8156), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0, pageErrs = 0;
const ck = (c, n, x = '') => { console.log(c ? 'OK  ' : 'FAIL', n, x); if (!c) bad++; return !!c; };
const cx = await b.newContext({viewport: {width: 640, height: 480}});
await cx.addInitScript(STUB);
const p = await cx.newPage();
p.on('pageerror', e => { pageErrs++; console.log('[pageerror]', (e.stack || e.message).slice(0, 250)); });
p.on('console', m => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 200)); });
const until = async (f, n, t = 180000) => ck(await p.waitForFunction(f, null, {timeout: t, polling: 400}).then(() => true).catch(() => false), n);
await p.goto('http://localhost:8156/index.html');
await until('window.__g && __g.ready', 'boot', 240000);
await p.locator('.start .go').waitFor({state: 'visible', timeout: 120000}).catch(() => {});
await p.evaluate(`document.querySelector('.start .go')?.click()`);
await until(`!document.querySelector(".campui").classList.contains("hide")`, 'camp');
await p.locator('.menu2').waitFor({state: 'visible', timeout: 60000}).catch(() => {});
await p.evaluate(`document.querySelector('.menu2')?.click()`);
await until(`document.querySelector('.card h2')?.textContent==='Settings'`, 'settings card');
const dcBtn = p.locator('.card button', {hasText: 'Device check'});
await dcBtn.waitFor({state: 'visible', timeout: 30000}).then(() => ck(true, 'Device check button present')).catch(() => ck(false, 'Device check button present'));
await p.evaluate(`[...document.querySelectorAll('.card button')].find(x=>/Device check/.test(x.textContent))?.click()`);
console.log('device check started, waiting for report (up to 10 min)...');
const rep = p.locator('.card .strep');
let got = false;
for (let i = 0; i < 45 && !got; i++) {
  got = await rep.isVisible().catch(() => false);
  if (!got) {
    const st = await p.evaluate(`({phase:__g.day.phase, busy:__g.day.busy, active:__g.st.active, mode:__g.st.mode, t:+(__g.st.t||0).toFixed(1), spd:+__g.car.speed.toFixed(1), card:document.querySelector('.card h2')?.textContent||null, logtail:(document.querySelector('.stlog')?.textContent||'').split('\n').slice(-2).join(' | ')})`).catch(() => null);
    console.log('progress', JSON.stringify(st));
    await p.waitForTimeout(20000);
  }
}
ck(got, 'report card appeared');
if (got) {
  const txt = await rep.innerText();
  console.log('===== REPORT =====\n' + txt + '\n===== END REPORT =====');
  ck(/t25:/.test(txt), 'report has real-loop t25');
  ck(/real-loop vs fixed-step t25/.test(txt), 'report has real-vs-fixed ratio line');
  const m = txt.match(/ratio ([0-9.]+)/);
  if (m) { const r = parseFloat(m[1]); ck(r >= .7 && r <= 1.4, 'ratio in healthy band (double-update would be ~0.5)', 'ratio=' + r); }
  ck(/SUMMARY: \d+ PASS, \d+ FAIL/.test(txt), 'report has SUMMARY');
  ck(/touch Go pedal/.test(txt), 'report has touch pedal check');
  const dl = await p.locator('.card button', {hasText: 'Download report'}).count();
  const cp = await p.locator('.card button', {hasText: 'Copy report'}).count();
  ck(dl >= 1 && cp >= 1, 'Download + Copy buttons present', `dl=${dl} cp=${cp}`);
  try { await p.screenshot({path: 'screenshots/t12-report.jpg', type: 'jpeg', quality: 65}); console.log('shot t12-report'); } catch (e) { console.log('shot fail', String(e).slice(0, 100)); }
}
ck(pageErrs === 0, 'zero page errors during self-test', 'count=' + pageErrs);
await cx.close(); await b.close(); s.close();
console.log(bad ? 'DONE failures ' + bad : 'DONE clean');
process.exit(bad ? 1 : 0);
