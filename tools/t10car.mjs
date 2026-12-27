// Launch-day car matrix (camp headings + track placements) + portrait HUD geometry measure.
// node tools/t10car.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8152), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
async function until(p, f, n, t = 180000) {
  const ok = await p.waitForFunction(f, null, {timeout: t, polling: 400}).then(() => true).catch(() => false);
  console.log(ok ? 'OK  ' : 'FAIL', n); return ok;
}
// --- desktop car matrix ---
{
  const cx = await b.newContext({viewport: {width: 1024, height: 768}});
  await cx.addInitScript(STUB);
  const p = await cx.newPage();
  p.on('pageerror', e => console.log('[pageerror]', (e.stack || e.message).slice(0, 250)));
  await p.goto('http://localhost:8152/index.html');
  await until(p, 'window.__g && __g.ready', 'boot');
  const matrix = await p.evaluate(`(()=>{ const car=__g.car; const cp=__g.r.w.j.camp.park; const T=__g.r.w.j.track;
const run=(label,setup)=>{ setup(); let vmax=0,t25=null,t55=null; const p0=[...car.p];
for(let i=0;i<7200;i++){ car.update(1/60,{steer:0,gas:1,brake:0}); const t=(i+1)/60, v=car.speed; if(v>vmax)vmax=v; if(t25===null&&v>=6.94)t25=t; if(t55===null&&v>=15.28)t55=t; }
return {label, t25:t25&&+t25.toFixed(2), t55:t55&&+t55.toFixed(2), vmax:+vmax.toFixed(2), kmh:+(vmax*3.6).toFixed(1), endV:+car.speed.toFixed(2), rough:+car.rough.toFixed(2), gear:car.gear, disp:+Math.hypot(car.p[0]-p0[0],car.p[2]-p0[2]).toFixed(0)}; };
const out=[];
out.push(run('camp h0', ()=>car.park(cp[0],cp[1],cp[2])));
out.push(run('camp h+90', ()=>car.park(cp[0],cp[1],cp[2]+Math.PI/2)));
out.push(run('camp h+180', ()=>car.park(cp[0],cp[1],cp[2]+Math.PI)));
out.push(run('camp h-90', ()=>car.park(cp[0],cp[1],cp[2]-Math.PI/2)));
out.push({label:'track length', n:T.length});
for(const i of [0, 50, 200, 500]){ if(i<T.length) out.push(run('track place '+i, ()=>car.place(i))); }
return out; })()`);
  for (const r of matrix) console.log('CAR', JSON.stringify(r));
  await cx.close();
}
// --- portrait HUD geometry ---
{
  const cx = await b.newContext({viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 1});
  await cx.addInitScript(STUB);
  const p = await cx.newPage();
  p.on('pageerror', e => console.log('[p2-pageerror]', (e.stack || e.message).slice(0, 250)));
  await p.goto('http://localhost:8152/index.html');
  await until(p, 'window.__g && __g.ready', 'port boot', 240000);
  await p.evaluate(`document.querySelector('.start .go')?.click()`);
  await until(p, `!document.querySelector(".campui").classList.contains("hide")`, 'port camp', 120000);
  await p.evaluate(`void __g.day.alone(null)`);
  await until(p, `__g.day.phase==='drive' && __g.day.busy===false && __g.r.fade>0.99`, 'port solo drive settled (geometry probe)', 300000);
  const geo = await p.evaluate(`(()=>{ const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {l:Math.round(r.left),t:Math.round(r.top),r:Math.round(r.right),b:Math.round(r.bottom),w:Math.round(r.width),h:Math.round(r.height),vis:r.width>0&&r.height>0}}; const overlap=(a,b)=>a&&b&&a.l<b.r&&b.l<a.r&&a.t<b.b&&b.t<a.b;
  const top=q('.hud .top'), perf=q('.hud .perf'), lig=q('.hud .lig'), bino=q('.hud .binobtn'), menu=q('.hud .menu'), stat=q('.hud .stat'), mini=q('.hud .mini'), goal=q('.hud .goal');
  return {vw:innerWidth, vh:innerHeight, scrollW:document.documentElement.scrollWidth, top, perf, lig, bino, menu, stat, mini, goal, statOverMini:overlap(stat,mini), menuOver: Math.max(...['perf','lig','bino','menu'].map(k=>({perf,lig,bino,menu}[k])?.r||0))}; })()`);
  console.log('PORT GEO', JSON.stringify(geo, null, 1));
  await cx.close();
}
await b.close(); s.close();
console.log('DONE');
