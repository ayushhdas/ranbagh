// Tablet check: build tag + test button live in Settings (not the title) + popup card size at 768x1024 touch viewport (serves .cache/site = preview content).
// node tools/t11card.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', '.cache/site/']], 8155), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
const ck = (c, n, x = '') => { console.log(c ? 'OK  ' : 'FAIL', n, x); if (!c) bad++; return !!c; };
const cx = await b.newContext({viewport: {width: 768, height: 1024}, hasTouch: true, isMobile: true, deviceScaleFactor: 1});
await cx.addInitScript(STUB);
const p = await cx.newPage();
p.on('pageerror', e => console.log('[pageerror]', (e.stack || e.message).slice(0, 250)));
const until = async (f, n, t = 180000) => ck(await p.waitForFunction(f, null, {timeout: t, polling: 400}).then(() => true).catch(() => false), n);
await p.goto('http://localhost:8155/index.html');
await until('window.__g && __g.ready', 'boot', 240000);
await p.locator('.start .go').waitFor({state: 'visible', timeout: 120000});
const tag = await p.evaluate(`[...document.querySelectorAll('.start p')].map(x=>x.textContent.trim()).filter(x=>/gentle-drive/.test(x))`);
ck(tag.length === 0, 'build tag off the start screen (Phase 1)', JSON.stringify(tag));
ck(await p.locator('.start .test').count() === 0, 'no test button on the start screen');
try { await p.screenshot({path: 'screenshots/t11-start.jpg', type: 'jpeg', quality: 65}); console.log('shot t11-start'); } catch (e) { console.log('shot fail', String(e).slice(0, 100)); }
const bb = await p.locator('.start .go').boundingBox();
await p.touchscreen.tap(bb.x + bb.width / 2, bb.y + bb.height / 2);
await until(`!document.querySelector(".campui").classList.contains("hide")`, 'camp (tap)');
await p.evaluate(`document.querySelector('.menu2')?.click()`);
await until(`document.querySelector('.card h2')?.textContent==='Settings'`, 'settings card');
const setTxt = await p.locator('.card').innerText();
ck(/gentle-drive/.test(setTxt), 'build tag in Settings');
ck(/Test this device/.test(setTxt), 'Test this device button in Settings');
try { await p.screenshot({path: 'screenshots/t11-settings.jpg', type: 'jpeg', quality: 65}); console.log('shot t11-settings'); } catch (e) { console.log('shot fail', String(e).slice(0, 100)); }
await p.evaluate(`[...document.querySelectorAll('.card .row button')].find(x=>x.textContent.trim()==='Done')?.click()`);
await until(`!document.querySelector('.card')`, 'settings closed');
const al = await p.locator('.campui .go.al').boundingBox();
await p.touchscreen.tap(al.x + al.width / 2, al.y + al.height / 2);
await until(`document.querySelector('.card h2')?.textContent==='Work in the forest'`, 'forest work card (tap)', 120000);
const geo = await p.evaluate(`(()=>{const r=document.querySelector('.card').getBoundingClientRect(); return {vw:innerWidth, vh:innerHeight, card:{w:Math.round(r.width), h:Math.round(r.height), l:Math.round(r.left), t:Math.round(r.top)}}})()`);
console.log('CARD GEO', JSON.stringify(geo));
try { await p.screenshot({path: 'screenshots/t11-card.jpg', type: 'jpeg', quality: 65}); console.log('shot t11-card'); } catch (e) { console.log('shot fail', String(e).slice(0, 100)); }
await cx.close(); await b.close(); s.close();
console.log(bad ? 'DONE failures ' + bad : 'DONE clean');
process.exit(bad ? 1 : 0);
