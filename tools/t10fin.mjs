// Turn-10 focused trace v2: guest drive -> Help them aboard (polled) -> End the drive now ->
// summary card -> Next day -> camp with payout. Desktop + portrait aboard taps.
// node tools/t10fin.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8143), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
const ck = (c, n) => { console.log(c ? 'OK  ' : 'FAIL', n); if (!c) bad++; return !!c; };
const until = async (p, f, n, t = 90000) => ck(await p.waitForFunction(f, null, {timeout: t, polling: 300}).then(() => true).catch(() => false), n);
async function mk(vp, mobile) {
  const cx = await b.newContext(mobile ? {viewport: vp, hasTouch: true, isMobile: true} : {viewport: vp});
  await cx.addInitScript(STUB);
  const p = await cx.newPage();
  p.on('pageerror', e => { bad++; console.log('[pageerror]', (e.stack || e.message).slice(0, 200)); });
  p.on('console', m => { if (m.type() === 'error') { bad++; console.log('[console]', m.text().slice(0, 180)); } });
  return {cx, p};
}
const aboardBtn = `[...document.querySelectorAll('.acts button')].find(x=>/aboard/i.test(x.textContent))`;
async function guestDrive(p, tag) {
  await p.goto('http://localhost:8143/index.html');
  await until(p, 'window.__g && __g.ready', tag + ' boot', 120000);
  await p.evaluate(`document.querySelector('.start .go')?.click()`);
  await until(p, '!document.querySelector(".campui").classList.contains("hide")', tag + ' camp', 60000);
  const money0 = await p.evaluate(`__g.day.s.money`);
  console.log(tag, 'starting money', money0);
  await p.evaluate(`document.querySelector('.go.bk')?.click()`);
  await until(p, `!!document.querySelector('.bk1')`, tag + ' bookings', 60000);
  await p.evaluate(`document.querySelector('.bk1')?.click()`);
  await until(p, `!!(${aboardBtn})`, tag + ' aboard button rendered', 240000);
  await p.evaluate(`(${aboardBtn})?.click()`);
  await until(p, `__g.day.phase==='drive' && __g.day.party`, tag + ' guest drive started', 240000);
  return money0;
}
// --- desktop guest finish ---
{
  const {cx, p} = await mk({width: 1024, height: 768}, false);
  const money0 = await guestDrive(p, '[desk]');
  await p.evaluate(`__g.inp.gas=1`);
  await p.waitForTimeout(5000);
  await p.evaluate(`__g.inp.gas=0`);
  await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keydown',{code:'Escape',bubbles:true}))`);
  await until(p, `!!document.querySelector('.card')`, 'settings in drive', 30000);
  const clicked = await p.evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='End the drive now'); if(b){b.click(); return true;} return false})()`);
  ck(clicked, 'End the drive now present in drive settings');
  let rev = false;
  const t0 = Date.now();
  while (Date.now() - t0 < 240000) {
    const st = await p.evaluate(`(()=>({phase:__g.day.phase,busy:__g.day.busy,party:__g.day.party?__g.day.party.id:null,day:__g.day.s.day,money:__g.day.s.money,card:document.querySelector('.card h2')?.textContent||null,rev:!!document.querySelector('.card .rev')}))()`).catch(() => null);
    console.log('finish+', ((Date.now() - t0) / 1000).toFixed(0) + 's', JSON.stringify(st));
    if (st && st.rev) { rev = true; break; }
    await p.waitForTimeout(4000);
  }
  ck(rev, 'guest summary card (.rev) appeared');
  if (rev) {
    await p.evaluate('__g.want=4');
    await p.waitForFunction('__g.want===0', null, {timeout: 45000, polling: 300}).catch(() => {});
    await p.screenshot({path: '/home/user/ranbagh/screenshots/t10-10-summary.jpg', type: 'jpeg', quality: 88, timeout: 60000}).catch(e => console.log('snapfail', String(e).slice(0, 100)));
    const nx = await p.evaluate(`(()=>{const b=[...document.querySelectorAll('.card button')].find(x=>/next day/i.test(x.textContent)); if(b){b.click(); return b.textContent.trim();} return null})()`);
    console.log('summary button:', nx);
    ck(!!nx, 'Next day button present');
  }
  await until(p, `__g.day.phase==='camp' && __g.day.s.day>=2`, 'Next day -> camp day 2', 180000);
  const after = await p.evaluate(`({day:__g.day.s.day, money:__g.day.s.money})`);
  console.log('after next day:', JSON.stringify(after), 'started at', money0);
  ck(after.money > money0, 'payout applied');
  await cx.close();
}
// --- portrait guest drive ---
{
  const {cx, p} = await mk({width: 390, height: 844}, true);
  await guestDrive(p, '[port]');
  await cx.close();
}
console.log(bad ? `DONE with ${bad} failures` : 'DONE clean');
await b.close(); s.close();
process.exit(bad ? 1 : 0);
