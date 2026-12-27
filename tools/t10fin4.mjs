// Definitive finish trace: verified End click, wraps with stacks on fade/clear/camp/start/next, 1s polling.
// node tools/t10fin4.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8146), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
const cx = await b.newContext({viewport: {width: 1024, height: 768}});
await cx.addInitScript(STUB);
await cx.addInitScript(`window.__errs=[]; addEventListener('unhandledrejection',e=>{window.__errs.push(String(e.reason&&e.reason.stack||e.reason).slice(0,500))});`);
const p = await cx.newPage();
p.on('pageerror', e => console.log('[pw]', (e.stack || e.message).slice(0, 250)));
p.on('console', m => { if (m.type() === 'error') console.log('[pw-console]', m.text().slice(0, 200)); });
const until = async (f, n, t = 120000) => { const ok = await p.waitForFunction(f, null, {timeout: t, polling: 300}).then(() => true).catch(() => false); console.log(ok ? 'OK  ' : 'FAIL', n); return ok; };
await p.goto('http://localhost:8146/index.html');
await until('window.__g && __g.ready', 'boot');
await p.evaluate(`document.querySelector('.start .go')?.click()`);
await until(`!document.querySelector(".campui").classList.contains("hide")`, 'camp');
await p.evaluate(`document.querySelector('.go.bk')?.click()`);
await until(`!!document.querySelector('.bk1')`, 'bookings');
await p.evaluate(`document.querySelector('.bk1')?.click()`);
const aboardBtn = `[...document.querySelectorAll('.acts button')].find(x=>/aboard/i.test(x.textContent))`;
await until(`!!(${aboardBtn})`, 'aboard button', 240000);
await p.evaluate(`(${aboardBtn})?.click()`);
await until(`__g.day.phase==='drive' && __g.day.party`, 'guest drive', 240000);
await until(`__g.day.busy===false && __g.r.fade>0.99`, 'board fade settled (busy clear)', 240000);
await p.evaluate(`__g.inp.gas=1`);
await p.waitForTimeout(3000);
await p.evaluate(`__g.inp.gas=0; window.__steps=[]; window.__t0=Date.now();
const lap=()=>((Date.now()-window.__t0)/1000).toFixed(1);
const wrap=(o,k,label,stack)=>{ const orig=o[k]; if(typeof orig!=='function'){window.__steps.push(label+' NOTFN'); return;} o[k]=function(...a){ const st=stack?(' @'+String(new Error().stack).split('\\n')[2]?.trim()):''; window.__steps.push(lap()+' '+label+' enter'+st); try { const r=orig.apply(this,a); if(r&&typeof r.then==='function') return r.then(v=>{window.__steps.push(lap()+' '+label+' resolved'); return v;},e=>{window.__steps.push(lap()+' '+label+' REJECTED '+String(e&&e.stack||e).slice(0,260)); throw e;}); window.__steps.push(lap()+' '+label+' ok'); return r; } catch(e){ window.__steps.push(lap()+' '+label+' THROW '+String(e&&e.stack||e).slice(0,260)); throw e; } }; };
const d=__g.day;
wrap(d,'fade','fade');
wrap(d.jobs,'clear','jobs.clear');
wrap(d,'hush','hush');
wrap(d,'line','line');
wrap(d,'reckon','reckon');
wrap(d,'camp','camp',true);
wrap(d,'start','start',true);
wrap(d,'next','next',true);
window.__steps.push(lap()+' instrumented');`);
await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keydown',{code:'Escape',bubbles:true}))`);
await until(`!!document.querySelector('.card')`, 'settings in drive', 30000);
const clicked = await p.evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='End the drive now'); if(b){b.click(); return true;} return false})()`);
console.log('End button clicked:', clicked);
let busySeen = false;
for (let i = 0; i < 90; i++) {
  const st = await p.evaluate(`({phase:__g.day.phase,busy:__g.day.busy,fade:+__g.r.fade.toFixed(2),fadeTo:__g.day.fadeTo,card:document.querySelector('.card h2')?.textContent||null,rev:!!document.querySelector('.card .rev')})`).catch(() => null);
  if (st && st.busy) busySeen = true;
  console.log('t+' + i + 's', JSON.stringify(st));
  if (st && (st.rev || st.phase === 'pay')) { console.log('pay/rev reached'); break; }
  if (st && st.phase === 'camp') { console.log('camp reached'); break; }
  await p.waitForTimeout(1000);
}
console.log('busy seen:', busySeen);
const out = await p.evaluate(`({steps:window.__steps, errs:window.__errs})`);
console.log('STEPS:'); for (const x of out.steps) console.log(' ', x);
console.log('ERRS:', JSON.stringify(out.errs));
await cx.close(); await b.close(); s.close();
