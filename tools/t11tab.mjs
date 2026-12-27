// Tablet-size touch verification: CDP touch-hold Go pedal (centre = full, low = feather), sample gas + HUD speed.
// node tools/t11tab.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8154), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
const ck = (c, n, x = '') => { console.log(c ? 'OK  ' : 'FAIL', n, x); if (!c) bad++; return !!c; };
const cx = await b.newContext({viewport: {width: 768, height: 1024}, hasTouch: true, isMobile: true, deviceScaleFactor: 1});
await cx.addInitScript(STUB);
const p = await cx.newPage();
p.on('pageerror', e => console.log('[pageerror]', (e.stack || e.message).slice(0, 250)));
p.on('console', m => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 200)); });
const until = async (f, n, t = 180000) => ck(await p.waitForFunction(f, null, {timeout: t, polling: 400}).then(() => true).catch(() => false), n);
await p.goto('http://localhost:8154/index.html');
await until('window.__g && __g.ready', 'tablet boot', 240000);
await p.locator('.start .go').waitFor({state: 'visible', timeout: 120000}).then(() => ck(true, 'tablet start button visible')).catch(() => ck(false, 'tablet start button visible'));
const bb = await p.locator('.start .go').boundingBox();
await p.touchscreen.tap(bb.x + bb.width / 2, bb.y + bb.height / 2);
await until(`!document.querySelector(".campui").classList.contains("hide")`, 'tablet camp (tap)', 120000);
await p.evaluate(`void __g.day.alone(null)`);
await until(`__g.day.phase==='drive' && __g.day.busy===false && __g.r.fade>0.99`, 'tablet solo drive settled', 300000);
const cdp = await cx.newCDPSession(p);
const poll = async (f, t = 60000) => p.waitForFunction(f, null, {timeout: t, polling: 300}).then(() => true).catch(() => false);
async function holdGo(label, fy, holdMs) {
  const box = await p.locator('.ped.gas').boundingBox();
  const x = box.x + box.width / 2, y = box.y + box.height * fy;
  await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x, y, id: 3}]});
  const on = await poll(`__g.inp.gas > 0.05`);
  const gas = await p.evaluate(`__g.inp.gas`).catch(() => null);
  const samples = [];
  const t0 = Date.now();
  while (Date.now() - t0 < holdMs) {
    const sp = await p.evaluate(`document.querySelector('.spd b').textContent`).catch(() => '?');
    samples.push(sp);
    await p.waitForTimeout(1000);
  }
  await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
  const off = await poll(`__g.inp.gas === 0`, 30000);
  console.log(label, 'gas=', gas, 'hudSpeedSamples=', samples.join(','), 'released=', off);
  return {on, off, gas, samples};
}
const full = await holdGo('tablet Go CENTRE press:', 0.4, 7000);
ck(full.on && full.off && full.gas > 0.9, 'tablet centre press = full gas, releases clean');
try { await p.screenshot({path: 'screenshots/t11-tablet.jpg', type: 'jpeg', quality: 65}); console.log('shot screenshots/t11-tablet.jpg'); } catch (e) { console.log('shot failed', String(e).slice(0, 100)); }
const feather = await holdGo('tablet Go LOW press:', 0.85, 4000);
ck(feather.on && feather.off && feather.gas > 0.2 && feather.gas < 0.85, 'tablet low press = feathered gas', 'gas=' + feather.gas);
await cx.close(); await b.close(); s.close();
console.log(bad ? 'DONE failures ' + bad : 'DONE clean');
process.exit(bad ? 1 : 0);
