// Turn-9 verification: all programs compile, launch/top/reverse/feather speeds,
// chase-camera obstacle pull-in, display sliders + persistence.
// node tools/t9probe.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', (process.env.SITE || 'dist') + '/']], 8139), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
const settleN = `for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0});`;
async function mkpage(vp) {
  const cx = await b.newContext({viewport: vp});
  await cx.addInitScript(STUB);
  const p = await cx.newPage();
  p.on('pageerror', e => { bad++; console.log('[pageerror]', (e.stack || e.message).slice(0, 300)); });
  p.on('console', m => { if (m.type() === 'error') { bad++; console.log('[console]', m.text().slice(0, 220)); } });
  return p;
}
const G = p => f => p.evaluate(f);
const until = async (p, f, n, t = 120000) => { const ok = await p.waitForFunction(f, null, {timeout: t, polling: 250}).then(() => true).catch(() => false); console.log(ok ? 'OK  ' : 'MISS', n); if (!ok) bad++; return ok; };

const p = await mkpage({width: 1024, height: 768});
await p.goto('http://localhost:8139/index.html');
await until(p, 'window.__g && __g.ready', 'boot');
const progState = await G(p)(`(()=>{const bad=Object.entries(__g.r.P).filter(([k,v])=>!v.ok).map(([k])=>k);return {n:Object.keys(__g.r.P).length, grassOk:__g.r.P.grass.ok, bad}})()`);
console.log('programs', JSON.stringify(progState), progState.n >= 28 && progState.grassOk && !progState.bad.length ? 'OK' : 'FAIL');
await G(p)(`document.querySelector('.start .go')?.click()`);
await until(p, '!document.querySelector(".campui").classList.contains("hide") || __g.day.phase==="drive"', 'camp ui');
await G(p)('__g.day.alone(null)');
await until(p, '__g.day.phase==="drive"', 'solo drive');

// (a) launch profile + top speed in one heading-0 run, then 4-heading top speed
const prof = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}let t25=-1,t55=-1,v2=0,v4=0,vmax=0;const car=__g.car;for(let i=1;i<=1500;i++){car.update(1/60,{steer:0,gas:1,brake:0});const v=car.speed;if(v>0){if(t25<0&&v>=6.944)t25=i/60;if(t55<0&&v>=15.278)t55=i/60;}vmax=Math.max(vmax,v);if(i===120)v2=v;if(i===240)v4=v;}return {t25:+(t25<0?99:t25).toFixed(2),t55:+(t55<0?99:t55).toFixed(2),v2:+v2.toFixed(2),v4:+v4.toFixed(2),vmax:+vmax.toFixed(2),kmh:+(Math.max(vmax,0)*3.6).toFixed(1)}})()`);
console.log('launch profile h0', JSON.stringify(prof));
console.log('  0-25kmh', prof.t25 >= 3.0 && prof.t25 <= 6.5 ? 'OK softer' : 'CHECK', '| 0-55kmh time', prof.t55);
let topMax = 0;
for (const h of [0, Math.PI / 2, Math.PI, -Math.PI / 2]) {
  const r = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],${h});${settleN}let m=0;for(let i=1;i<=1800;i++){__g.car.update(1/60,{steer:0,gas:1,brake:0});m=Math.max(m,__g.car.speed);}return {h:${h.toFixed(2)},max:+m.toFixed(2),kmh:+(m*3.6).toFixed(1)}})()`);
  console.log('fwd run', JSON.stringify(r));
  topMax = Math.max(topMax, r.max);
}
console.log('top speed', topMax.toFixed(2), 'm/s =', (topMax * 3.6).toFixed(1), 'km/h', topMax >= 14.5 && topMax <= 17.4 ? 'OK 58-60 band' : 'CHECK');
const rev = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}let m=0;for(let i=0;i<720;i++){__g.car.update(1/60,{steer:0,gas:0,brake:1});m=Math.min(m,__g.car.speed);}return {v:+m.toFixed(2),kmh:+(Math.abs(m)*3.6).toFixed(1),gear:__g.car.gear}})()`);
console.log('reverse', JSON.stringify(rev), rev.v < -2.8 && rev.v > -4.8 ? 'OK rev band' : 'CHECK rev');
const fea = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}const x0=__g.car.p[0],z0=__g.car.p[2];for(let i=0;i<480;i++)__g.car.update(1/60,{steer:0,gas:.2,brake:0});return {v:+__g.car.speed.toFixed(2),dist:+Math.hypot(__g.car.p[0]-x0,__g.car.p[2]-z0).toFixed(2)}})()`);
console.log('feather gas .2 for 8s', JSON.stringify(fea), fea.v > 0 && fea.v < 1.8 ? 'OK crawl' : 'CHECK crawl');

// (b) chase-camera pull-in around a solid obstacle
const camR = await G(p)(`(()=>{const g=__g,w=g.r.w,car=g.car,cp=w.j.camp.park;const s=w.spot(cp[0],cp[2]);car.park(s.x,s.z,s.h);${settleN}
let best=null;w.near(car.p[0],car.p[2],o=>{if(o[3]&&(!best||o[2]>best[2]))best=o;});if(!best)return {err:'no solid near spot'};
const dx=car.p[0]-best[0],dz=car.p[2]-best[1],L=Math.hypot(dx,dz)||1,ux=dx/L,uz=dz/L;const hd=Math.atan2(ux,-uz);
car.park(best[0]+ux*(best[2]+1.7),best[1]+uz*(best[2]+1.7),hd);${settleN}
const cam=g.cam;cam.set('chase',car);for(let i=0;i<45;i++)cam.update(1/60,car,0,0,0,false,800);
const vp=cam.view.p;const dc=Math.hypot(vp[0]-best[0],vp[2]-best[1]),toCar=Math.hypot(vp[0]-car.p[0],vp[2]-car.p[2]);
car.park(s.x,s.z,s.h);${settleN}cam.set('chase',car);for(let i=0;i<45;i++)cam.update(1/60,car,0,0,0,false,800);
const vp2=cam.view.p;const openD=Math.hypot(vp2[0]-car.p[0],vp2[2]-car.p[2]);
return {rad:+best[2].toFixed(2),margin:+(dc-best[2]).toFixed(2),pulled:+toCar.toFixed(2),open:+openD.toFixed(2),camY:+vp[1].toFixed(2),ground:+w.height(vp[0],vp[2]).toFixed(2)}})()`);
console.log('camera pull-in', JSON.stringify(camR));
console.log(camR.margin > 0 && camR.pulled < camR.open - 0.8 ? 'OK pull-in' : 'FAIL pull-in');

// (c) display sliders
await G(p)(`__g.settings()`);
const dInfo = await G(p)(`(()=>{const sl=[...document.querySelectorAll('.dsl')].map(i=>({k:i.dataset.k,min:i.min,max:i.max,val:i.value}));const rb=[...document.querySelectorAll('button')].find(b=>b.textContent==='Reset display');return {sl,hasReset:!!rb}})()`);
console.log('sliders', JSON.stringify(dInfo));
const filt1 = await G(p)(`(()=>{const set=(k,v)=>{const el=document.querySelector('.dsl[data-k="'+k+'"]');el.value=String(v);el.dispatchEvent(new Event('input',{bubbles:true}));};set('b',120);set('c',110);set('s',75);return {filter:document.querySelector('#c').style.filter,stored:localStorage.getItem('rb.display'),disp:__g.disp}})()`);
console.log('after set 120/110/75', JSON.stringify(filt1));
const filt2 = await G(p)(`(()=>{[...document.querySelectorAll('button')].find(b=>b.textContent==='Reset display')?.click();return {filter:document.querySelector('#c').style.filter,stored:localStorage.getItem('rb.display'),vals:[...document.querySelectorAll('.dsl')].map(i=>i.value)}})()`);
console.log('after reset', JSON.stringify(filt2));
await G(p)(`(()=>{const el=document.querySelector('.dsl[data-k="b"]');el.value='85';el.dispatchEvent(new Event('input',{bubbles:true}));})()`);
await p.reload({timeout: 120000});
await until(p, 'window.__g && __g.ready', 'boot after reload');
const filt3 = await G(p)(`(()=>({filter:document.querySelector('#c').style.filter,disp:__g.disp}))()`);
console.log('after reload', JSON.stringify(filt3), filt3.disp.b === 85 && filt3.filter.includes('brightness(85%)') ? 'OK persist' : 'FAIL persist');

console.log(bad ? `DONE with ${bad} errors` : 'DONE clean, zero errors');
await b.close(); s.close();
process.exit(bad ? 1 : 0);
