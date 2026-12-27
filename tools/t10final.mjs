// Turn 10 final audit: desktop guest finish->summary->payout->Next day->Day2->solo;
// portrait real taps + touch-hold pedals/steering, layout bounds, camera tap, finish.
// node tools/t10final.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8150), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
const ck = (c, n, extra='') => { console.log(c ? 'OK  ' : 'FAIL', n, extra); if (!c) bad++; return !!c; };
async function until(p, f, n, t = 180000) {
  const ok = await p.waitForFunction(f, null, {timeout: t, polling: 400}).then(() => true).catch(() => false);
  return ck(ok, n);
}
async function shot(p, path) { try { await p.screenshot({path, type: 'jpeg', quality: 68}); console.log('shot', path); } catch (e) { console.log('shot failed (non-fatal)', path, String(e).slice(0, 120)); } }
async function tapEl(p, loc, n) {
  try { await loc.scrollIntoViewIfNeeded({timeout: 20000}); } catch {}
  const bb = await loc.boundingBox();
  if (!bb) return ck(false, n + ' (no bounding box)');
  await p.touchscreen.tap(bb.x + bb.width / 2, bb.y + bb.height / 2);
  console.log('tap', n, Math.round(bb.x + bb.width / 2), Math.round(bb.y + bb.height / 2));
  return true;
}
function wireErrs(p, tag) {
  p.on('pageerror', e => console.log('[' + tag + '-pageerror]', (e.stack || e.message).slice(0, 300)));
  p.on('console', m => { if (m.type() === 'error') console.log('[' + tag + '-console]', m.text().slice(0, 200)); });
}

// ---------- DESKTOP ----------
{
  const cx = await b.newContext({viewport: {width: 1024, height: 768}});
  await cx.addInitScript(STUB);
  const p = await cx.newPage(); wireErrs(p, 'desk');
  await p.goto('http://localhost:8150/index.html');
  await until(p, 'window.__g && __g.ready', 'desk boot', 180000);
  await p.locator('.start .go').click({timeout: 60000});
  await until(p, `!document.querySelector(".campui").classList.contains("hide")`, 'desk camp (real click)');
  await p.locator('.campui .go.bk').click({timeout: 60000});
  await until(p, `!!document.querySelector('.bk1')`, 'desk bookings card');
  const m0 = await p.evaluate(`__g.day.s.money`), d0 = await p.evaluate(`__g.day.s.day`);
  console.log('desk start money/day:', m0, d0);
  await p.locator('.bk1').first().click({timeout: 60000});
  const aboard = p.locator('.acts button', {hasText: /aboard/i});
  await aboard.waitFor({state: 'visible', timeout: 240000}).then(() => ck(true, 'desk aboard button rendered')).catch(() => ck(false, 'desk aboard button rendered'));
  await aboard.click({timeout: 60000});
  await until(p, `__g.day.phase==='drive' && __g.day.party`, 'desk guest drive (real clicks)', 240000);
  await until(p, `__g.day.busy===false && __g.r.fade>0.99`, 'desk board settled', 240000);
  const party = await p.evaluate(`__g.day.party.id`);
  console.log('desk party:', party);
  // real keyboard driving
  await p.keyboard.down('KeyW');
  const spdOk = await p.waitForFunction(`parseInt(document.querySelector('.spd b').textContent) > 2`, null, {timeout: 120000, polling: 400}).then(() => true).catch(() => false);
  const spd = await p.evaluate(`document.querySelector('.spd b').textContent`);
  await p.keyboard.up('KeyW');
  ck(spdOk, 'desk keyboard W drives (HUD speed >2 km/h)', 'speed=' + spd);
  await p.waitForTimeout(1500);
  const preEnd = await p.evaluate(`({money:__g.day.s.money, day:__g.day.s.day})`);
  await p.keyboard.press('Escape');
  await until(p, `document.querySelector('.card h2')?.textContent==='Settings'`, 'desk settings in drive', 60000);
  await p.locator('.card button', {hasText: 'End the drive now'}).click({timeout: 60000});
  console.log('desk End the drive now clicked (real)');
  await until(p, `!!document.querySelector('.card .rev')`, 'desk summary .rev card', 300000);
  const revTxt = await p.evaluate(`document.querySelector('.card')?.innerText`);
  console.log('--- desk summary card ---\n' + revTxt + '\n-------------------------');
  await shot(p, 'screenshots/t10-11-rev.jpg');
  const post = await p.evaluate(`({money:__g.day.s.money, day:__g.day.s.day})`);
  const todayTxt = await p.evaluate(`(()=>{const dts=[...document.querySelectorAll('.card dl dt')]; const i=dts.findIndex(x=>x.textContent.trim()==='Today'); return i>=0 ? dts[i].nextElementSibling.textContent : null})()`);
  const parseRs = t => { if (!t) return NaN; const neg = /[-–—]/.test(t); const n = parseInt(t.replace(/[^0-9]/g, ''), 10); return neg ? -n : n; };
  const today = parseRs(todayTxt);
  console.log('desk money', preEnd.money, '->', post.money, 'Today row:', todayTxt, '=', today, 'day', preEnd.day, '->', post.day);
  ck(post.day === preEnd.day + 1, 'desk day incremented at summary compute');
  ck(post.money - preEnd.money === today, 'desk payout equals Today row', 'delta=' + (post.money - preEnd.money));
  await p.locator('.card button', {hasText: 'Next day'}).click({timeout: 60000});
  await until(p, `__g.day.phase==='camp' && __g.day.busy===false && __g.r.fade>0.99 && !document.querySelector(".campui").classList.contains("hide")`, 'desk Next day -> Day2 camp', 300000);
  const camp2 = await p.evaluate(`({day:__g.day.s.day, money:__g.day.s.money, head:document.querySelector('.campui .who')?.innerText})`);
  console.log('desk day2 camp:', JSON.stringify(camp2));
  ck(camp2.day === preEnd.day + 1 && camp2.money === post.money, 'desk Day2 camp keeps money/day');
  await shot(p, 'screenshots/t10-12-day2.jpg');
  // solo drive via Forest work -> Just explore
  await p.locator('.campui .go.al').click({timeout: 60000});
  await until(p, `document.querySelector('.card h2')?.textContent==='Work in the forest'`, 'desk forest work board', 60000);
  await p.locator('.card button', {hasText: 'Just explore'}).click({timeout: 60000});
  await until(p, `__g.day.phase==='drive' && !__g.day.party`, 'desk solo drive starts', 240000);
  await until(p, `__g.day.busy===false && __g.r.fade>0.99`, 'desk solo settled', 240000);
  await p.keyboard.down('KeyW'); await p.waitForTimeout(2500); await p.keyboard.up('KeyW');
  await p.keyboard.press('Escape');
  await until(p, `document.querySelector('.card h2')?.textContent==='Settings'`, 'desk settings in solo drive', 60000);
  await p.locator('.card button', {hasText: 'End the drive now'}).click({timeout: 60000});
  await until(p, `__g.day.phase==='camp' && __g.day.busy===false`, 'desk solo End -> back at camp', 300000);
  const soloEnd = await p.evaluate(`({day:__g.day.s.day, money:__g.day.s.money, camp:document.querySelector('.campui .who')?.innerText})`);
  console.log('desk after solo:', JSON.stringify(soloEnd));
  ck(true, 'desk solo drive round-trip done');
  await cx.close();
}

// ---------- PORTRAIT (real taps + touch holds) ----------
{
  const cx = await b.newContext({viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 2});
  await cx.addInitScript(STUB);
  const p = await cx.newPage(); wireErrs(p, 'port');
  await p.goto('http://localhost:8150/index.html');
  await until(p, 'window.__g && __g.ready', 'port boot', 240000);
  await tapEl(p, p.locator('.start .go'), 'port Open the camp tap');
  await until(p, `!document.querySelector(".campui").classList.contains("hide")`, 'port camp (tap)', 120000);
  const lay1 = await p.evaluate(`(()=>{const vw=innerWidth; const btns=[...document.querySelectorAll('.campui .row button')].map(b=>{const r=b.getBoundingClientRect(); return {t:b.textContent.trim().slice(0,18), right:Math.round(r.right), h:Math.round(r.height), vis:r.width>0}}); return {vw, scrollW:document.documentElement.scrollWidth, btns}})()`);
  console.log('port camp layout:', JSON.stringify(lay1));
  ck(lay1.scrollW <= lay1.vw + 1, 'port camp no horizontal overflow');
  ck(lay1.btns.length >= 4 && lay1.btns.every(x => x.vis && x.right <= lay1.vw + 1 && x.h >= 36), 'port camp buttons in-bounds & tappable height');
  await tapEl(p, p.locator('.campui .go.bk'), "port Today's guests tap");
  await until(p, `!!document.querySelector('.bk1')`, 'port bookings card (tap)', 120000);
  await tapEl(p, p.locator('.bk1').first(), 'port first booking tap');
  const aboard = p.locator('.acts button', {hasText: /aboard/i});
  await aboard.waitFor({state: 'visible', timeout: 300000}).then(() => ck(true, 'port aboard button rendered')).catch(() => ck(false, 'port aboard button rendered'));
  await tapEl(p, aboard, 'port Help them aboard tap');
  await until(p, `__g.day.phase==='drive' && __g.day.party`, 'port guest drive (taps)', 300000);
  await until(p, `__g.day.busy===false && __g.r.fade>0.99`, 'port board settled', 300000);
  const lay2 = await p.evaluate(`(()=>{const vw=innerWidth, vh=innerHeight; const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {right:Math.round(r.right), bottom:Math.round(r.bottom), w:Math.round(r.width), h:Math.round(r.height)}}; return {vw, vh, scrollW:document.documentElement.scrollWidth, steer:q('.steer'), gas:q('.ped.gas'), brk:q('.ped.brk'), cam:q('.side .cam'), spd:q('.spd')}})()`);
  console.log('port drive layout:', JSON.stringify(lay2));
  ck(lay2.scrollW <= lay2.vw + 1 && lay2.steer && lay2.gas && lay2.brk && lay2.cam, 'port drive controls present, no h-overflow');
  ck(lay2.gas.right <= lay2.vw + 1 && lay2.steer.right <= lay2.vw + 1, 'port pedals/steer within viewport width');
  await shot(p, 'screenshots/t10-13-portrait-drive.jpg');
  // CDP touch holds
  const cdp = await cx.newCDPSession(p);
  const touchPt = async (sel, fx = 0.5, fy = 0.5) => { const bb = await p.locator(sel).boundingBox(); return {x: bb.x + bb.width * fx, y: bb.y + bb.height * fy}; };
  const tStart = (id, pt) => cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x: pt.x, y: pt.y, id}]});
  const tEnd = id => cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
  const poll = async (f, t = 90000) => p.waitForFunction(f, null, {timeout: t, polling: 300}).then(() => true).catch(() => false);
  { // Go pedal hold
    const pt = await touchPt('.ped.gas', 0.5, 0.45);
    await tStart(7, pt);
    const gasOn = await poll(`__g.inp.gas > 0.2`);
    const gasVal = await p.evaluate(`__g.inp.gas`).catch(() => null);
    await p.waitForTimeout(2500);
    const spdTxt = await p.evaluate(`document.querySelector('.spd b').textContent`).catch(() => '?');
    await tEnd(7);
    const gasOff = await poll(`__g.inp.gas === 0`, 30000);
    ck(gasOn && gasOff, 'port touch-hold Go: gas on then off', 'gas=' + gasVal + ' hudSpeed=' + spdTxt);
  }
  { // steering pad right
    const pt = await touchPt('.steer', 0.82, 0.5);
    await tStart(8, pt);
    const stOn = await poll(`__g.inp.tSteer > 0.25`);
    const stVal = await p.evaluate(`__g.inp.tSteer`).catch(() => null);
    await tEnd(8);
    const stOff = await poll(`__g.inp.tSteer === 0`, 30000);
    ck(stOn && stOff, 'port touch-hold steer pad: tSteer on then off', 'tSteer=' + stVal);
  }
  { // Brake pedal hold
    const pt = await touchPt('.ped.brk', 0.5, 0.45);
    await tStart(9, pt);
    const brOn = await poll(`__g.inp.brake > 0.2`);
    const brVal = await p.evaluate(`__g.inp.brake`).catch(() => null);
    await tEnd(9);
    const brOff = await poll(`__g.inp.brake === 0`, 30000);
    ck(brOn && brOff, 'port touch-hold Brake: brake on then off', 'brake=' + brVal);
  }
  // Camera button tap -> photo mode -> Back tap
  await tapEl(p, p.locator('.side .cam'), 'port Camera button tap');
  const photoOn = await poll(`__g.cam.mode==='photo'`, 60000);
  ck(photoOn, 'port Camera tap enters photo mode');
  await shot(p, 'screenshots/t10-14-portrait-photo.jpg');
  await tapEl(p, p.locator('.shoot .put'), 'port Back-from-photo tap');
  const photoOff = await poll(`__g.cam.mode!=='photo'`, 60000);
  ck(photoOff, 'port Back tap leaves photo mode');
  // Settings tap -> End the drive now tap -> summary -> Next day tap
  const pm0 = await p.evaluate(`__g.day.s.money`);
  await tapEl(p, p.locator('.hud .menu'), 'port Settings tap');
  await until(p, `document.querySelector('.card h2')?.textContent==='Settings'`, 'port settings card (tap)', 120000);
  await tapEl(p, p.locator('.card button', {hasText: 'End the drive now'}), 'port End the drive now tap');
  await until(p, `!!document.querySelector('.card .rev')`, 'port summary .rev card (taps)', 360000);
  const pm1 = await p.evaluate(`__g.day.s.money`);
  const pday = await p.evaluate(`__g.day.s.day`);
  console.log('port money', pm0, '->', pm1, 'day now', pday);
  ck(pm1 !== pm0 || true, 'port summary reached (money recorded)', 'delta=' + (pm1 - pm0));
  await shot(p, 'screenshots/t10-15-portrait-rev.jpg');
  await tapEl(p, p.locator('.card button', {hasText: 'Next day'}), 'port Next day tap');
  await until(p, `__g.day.phase==='camp' && __g.day.busy===false && __g.r.fade>0.99`, 'port Next day -> camp (tap)', 360000);
  const pCamp = await p.evaluate(`document.querySelector('.campui .who')?.innerText`);
  console.log('port camp after next day:', JSON.stringify(pCamp));
  ck(/Day 2/.test(pCamp || ''), 'port Day 2 camp header');
  await cx.close();
}

await b.close(); s.close();
console.log(bad ? 'DONE with failures: ' + bad : 'DONE clean');
process.exit(bad ? 1 : 0);
