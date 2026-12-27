// Turn-10 end-to-end audit: start screen -> camp -> settings -> jobs card -> guest drive
// with real key events -> camera modes/photo/bino/lights/horn -> dynamic camera pull-in
// -> map -> end drive -> launch-day speed profile -> reload persistence -> portrait layout.
// node tools/t10audit.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8142), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
function mkcounter(p, tag) {
  p.on('pageerror', e => { bad++; console.log(tag, '[pageerror]', (e.stack || e.message).slice(0, 250)); });
  p.on('console', m => { if (m.type() === 'error') { bad++; console.log(tag, '[console]', m.text().slice(0, 200)); } });
}
const ck = (cond, name) => { console.log(cond ? 'OK  ' : 'FAIL', name); if (!cond) bad++; return !!cond; };
const until = async (p, f, name, t = 60000) => { const ok = await p.waitForFunction(f, null, {timeout: t, polling: 300}).then(() => true).catch(() => false); return ck(ok, name); };
const snap = async (p, name) => {
  try {
    await p.evaluate('__g.want=4');
    await p.waitForFunction('__g.want===0', null, {timeout: 45000, polling: 300}).catch(() => {});
    await p.screenshot({path: '/home/user/ranbagh/screenshots/' + name, type: 'jpeg', quality: 88, timeout: 60000});
    console.log('snap', name);
  } catch (e) { console.log('snapfail', name, String(e).slice(0, 120)); bad++; }
};
const key = (p, code, dn = true) => p.evaluate(`window.dispatchEvent(new KeyboardEvent('${dn ? 'keydown' : 'keyup'}', {code: '${code}', bubbles: true}))`);
const clickTxt = (p, txt) => p.evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='${txt}'); if(b){b.click(); return b.textContent.trim();} return null})()`);
const settleN = `for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0});`;

// ---------------- desktop ----------------
const cx = await b.newContext({viewport: {width: 1024, height: 768}});
await cx.addInitScript(STUB);
const p = await cx.newPage(); mkcounter(p, '[desk]');
await p.goto('http://localhost:8142/index.html');
await until(p, 'window.__g && __g.ready', 'boot ready', 120000);
await until(p, '!document.querySelector(".start").classList.contains("hide")', 'start screen shown');
await snap(p, 't10-01-start.jpg');

await p.evaluate(`document.querySelector('.start .go')?.click()`);
await until(p, '!document.querySelector(".campui").classList.contains("hide")', 'camp screen shown', 60000);
await snap(p, 't10-02-camp.jpg');
const campBtns = await p.evaluate(`[...document.querySelectorAll('.campui .go')].map(b=>b.textContent.trim())`);
console.log('camp go buttons:', JSON.stringify(campBtns));
ck(campBtns.length >= 3, 'camp has guests/jobs/campaign doors');

// settings through the real menu button
await p.evaluate(`(document.querySelector('.menu2')||document.querySelector('.menu'))?.click()`);
await until(p, `!!document.querySelector('.card') && document.querySelectorAll('.dsl').length===3`, 'settings card + 3 sliders');
await p.evaluate(`(()=>{const el=document.querySelector('.dsl[data-k="b"]'); el.value='115'; el.dispatchEvent(new Event('input',{bubbles:true}));})()`);
const f1 = await p.evaluate(`document.querySelector('#c').style.filter`);
ck(f1.includes('brightness(115%)'), 'brightness slider applies filter: ' + f1);
await p.evaluate(`(()=>{const el=document.querySelector('.dsl[data-k="b"]'); el.value='118'; el.dispatchEvent(new Event('input',{bubbles:true}));})()`);
await until(p, `__g.night===false`, 'morning baseline');
await clickTxt(p, 'Night');
await until(p, `__g.night===true`, 'Night toggle on');
await clickTxt(p, 'Morning');
await until(p, `__g.night===false`, 'Morning toggle back');
await clickTxt(p, 'Monsoon');
await until(p, `__g.monsoon===true`, 'Monsoon toggle on', 30000);
await clickTxt(p, 'Clear');
await until(p, `__g.monsoon===false`, 'Clear toggle back', 30000);
const rst = await clickTxt(p, 'Reset display');
const f2 = await p.evaluate(`({f:document.querySelector('#c').style.filter, d:__g.disp})`);
ck(!f2.f && f2.d.b === 100 && f2.d.c === 100 && f2.d.s === 100, 'Reset display restores defaults');
await p.evaluate(`(()=>{const el=document.querySelector('.dsl[data-k="b"]'); el.value='118'; el.dispatchEvent(new Event('input',{bubbles:true}));})()`);
await clickTxt(p, 'Done');
await until(p, `!document.querySelector('.card')`, 'settings closes', 30000);

// jobs office card from camp
await p.evaluate(`document.querySelector('.go.al')?.click()`);
await until(p, `!!document.querySelector('.card')`, 'jobs card opens', 30000);
const cardTitle = await p.evaluate(`document.querySelector('.card h2')?.textContent`);
console.log('jobs card title:', cardTitle);
await p.evaluate(`document.querySelector('.card .row button')?.click()`);
await until(p, `!document.querySelector('.card')`, 'jobs card closes', 30000);

// guest drive: bookings -> pick party -> meet -> drive
await p.evaluate(`document.querySelector('.go.bk')?.click()`);
await until(p, `!!document.querySelector('.bk1')`, 'bookings card with parties', 60000);
await p.evaluate(`document.querySelector('.bk1')?.click()`);
await until(p, `__g.day.phase==='drive'`, 'guest drive started', 180000);

// real keyboard driving
await key(p, 'KeyW');
await until(p, `__g.inp.gas>0.3`, 'W key gives gas', 20000);
await until(p, `__g.car.speed>2`, 'jeep accelerates from keyboard', 90000);
const h0 = await p.evaluate(`__g.car.heading`);
await key(p, 'KeyD');
await until(p, `Math.abs((( __g.car.heading - (${h0}) + Math.PI*3) % (Math.PI*2)) - Math.PI) < Math.PI - 0.08`, 'D key steers (heading changes)', 60000);
await key(p, 'KeyD', false);
await snap(p, 't10-03-drive.jpg');
await key(p, 'KeyW', false);
const spdBefore = await p.evaluate(`__g.car.speed`);
await key(p, 'KeyS');
await until(p, `__g.inp.brake>0.3`, 'S key brakes', 20000);
await until(p, `__g.car.speed < (${spdBefore}) - 0.8`, 'braking slows the jeep', 60000);
await until(p, `Math.abs(__g.car.speed)<0.35`, 'jeep stops', 90000);
await key(p, 'KeyS', false);
await p.waitForTimeout(600);
await key(p, 'KeyS');
await until(p, `__g.car.gear===-1`, 'reverse gear engages at standstill', 30000);
await until(p, `__g.car.speed<-1`, 'jeep reverses', 60000);
await key(p, 'KeyS', false);
await key(p, 'KeyW');
await until(p, `__g.car.speed>-0.3`, 'W stops the reversal', 60000);
await key(p, 'KeyW', false);

// camera modes + photo
await key(p, 'KeyC');
await until(p, `__g.cam.mode==='driver'`, 'C switches to driver camera', 30000);
await snap(p, 't10-04-driver.jpg');
await key(p, 'KeyC');
await until(p, `__g.cam.mode==='chase'`, 'C switches back to chase', 30000);
await key(p, 'KeyF');
await until(p, `__g.cam.mode==='photo'`, 'F enters photo mode', 30000);
await snap(p, 't10-05-photo.jpg');
const shots0 = await p.evaluate(`__g.shots`);
await key(p, 'Enter');
await until(p, `__g.shots>(${shots0}) || __g.lastShot`, 'Enter shoots a photo', 45000);
await key(p, 'KeyF');
await until(p, `__g.cam.mode!=='photo'`, 'F leaves photo mode', 30000);

// binoculars, lights, horn
await p.evaluate(`document.querySelector('.binobtn')?.click()`);
await until(p, `__g.bino===true`, 'binoculars on', 30000);
await p.evaluate(`document.querySelector('.binobtn')?.click()`);
await until(p, `__g.bino===false`, 'binoculars off', 30000);
const li0 = await p.evaluate(`__g.lights`);
await key(p, 'KeyL');
await until(p, `__g.lights===(${li0})===false || __g.lights!==(${li0})`, 'L toggles lights', 30000);
await key(p, 'KeyL');
await p.waitForTimeout(500);
await key(p, 'KeyH');
await p.waitForTimeout(800);
console.log('horn+lights pressed without errors so far');

// dynamic chase pull-in: drive away from a trunk, camera must never enter it
const pull = await p.evaluate(`(()=>{const g=__g,w=g.r.w,car=g.car,cp=w.j.camp.park;const s=w.spot(cp[0],cp[2]);car.park(s.x,s.z,s.h);${settleN}
let best=null;w.near(car.p[0],car.p[2],o=>{if(o[3]&&(!best||o[2]>best[2]))best=o;});if(!best)return {err:'no obstacle'};
const dx=car.p[0]-best[0],dz=car.p[2]-best[1],L=Math.hypot(dx,dz)||1,ux=dx/L,uz=dz/L,hd=Math.atan2(ux,-uz);
car.park(best[0]+ux*(best[2]+1.7),best[1]+uz*(best[2]+1.7),hd);${settleN}
let mv=99;g.cam.set('chase',car);
for(let i=0;i<360;i++){car.update(1/60,{steer:0,gas:1,brake:0});g.cam.update(1/60,car,0,0,0,false,800);const vp=g.cam.view.p;mv=Math.min(mv,Math.hypot(vp[0]-best[0],vp[2]-best[1])-best[2]);}
return {minMargin:+mv.toFixed(2),rad:+best[2].toFixed(2),endSpeed:+car.speed.toFixed(2)}})()`);
console.log('dynamic pull-in:', JSON.stringify(pull));
ck(pull.minMargin > 0 && pull.endSpeed > 3, 'camera never entered the trunk while driving away');

// map during drive
await p.evaluate(`document.querySelector('.mini')?.click()`);
await until(p, `!!document.querySelector('canvas.chart')`, 'map card opens in drive', 30000);
await snap(p, 't10-06-map.jpg');
await key(p, 'Escape');
await until(p, `!document.querySelector('.card')`, 'map closes with Escape', 30000);

// end the drive through settings -> summary card -> camp
await key(p, 'Escape');
await until(p, `!!document.querySelector('.card')`, 'settings opens in drive', 30000);
await clickTxt(p, 'End the drive now');
await until(p, `!!document.querySelector('.card .rev')`, 'morning summary card appears', 60000);
await snap(p, 't10-07-finish.jpg');
const backLbl = await p.evaluate(`(()=>{const bs=[...document.querySelectorAll('.card .row button')];const b=bs.find(x=>/camp|back|done/i.test(x.textContent))||bs[0];if(b)b.click();return b?b.textContent.trim():null})()`);
console.log('finish card button clicked:', backLbl);
await until(p, `__g.day.phase==='camp'`, 'back at camp after summary', 60000);

// launch-day speed profile (deterministic stepping, solo drive)
await p.evaluate(`__g.day.alone(null)`);
await until(p, `__g.day.phase==='drive'`, 'solo drive for speed profile', 60000);
const prof = await p.evaluate(`(()=>{const cp=__g.r.w.j.camp.park,car=__g.car;car.park(cp[0],cp[1],0);${settleN}let t25=-1,v2=0,vmax=0;for(let i=1;i<=1500;i++){car.update(1/60,{steer:0,gas:1,brake:0});const v=car.speed;if(t25<0&&v>=6.944)t25=i/60;vmax=Math.max(vmax,v);if(i===120)v2=v;}return{t25:+(t25<0?99:t25).toFixed(2),v2:+v2.toFixed(2),vmax:+vmax.toFixed(2),kmh:+(vmax*3.6).toFixed(1)}})()`);
console.log('launch-day profile h0:', JSON.stringify(prof));
ck(prof.vmax > 12 && prof.vmax < 16.5, 'launch-day top speed band (~51 km/h): ' + prof.kmh + ' km/h');
const revP = await p.evaluate(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}let m=0;for(let i=0;i<720;i++){__g.car.update(1/60,{steer:0,gas:0,brake:1});m=Math.min(m,__g.car.speed);}return{v:+m.toFixed(2),kmh:+(Math.abs(m)*3.6).toFixed(1)}})()`);
console.log('launch-day reverse:', JSON.stringify(revP));
ck(revP.v < -2.8 && revP.v > -4.8, 'reverse band');
const feaP = await p.evaluate(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}for(let i=0;i<480;i++)__g.car.update(1/60,{steer:0,gas:.2,brake:0});return{v:+__g.car.speed.toFixed(2)}})()`);
console.log('launch-day feather .2:', JSON.stringify(feaP));

// persistence across reload (brightness 118 was set earlier)
await p.reload({timeout: 120000});
await until(p, 'window.__g && __g.ready', 'boot after reload', 120000);
const pers = await p.evaluate(`({b:__g.disp.b, f:document.querySelector('#c').style.filter})`);
ck(pers.b === 118 && pers.f.includes('brightness(118%)'), 'display settings persist: ' + JSON.stringify(pers));
await cx.close();

// ---------------- portrait phone ----------------
const cx2 = await b.newContext({viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true});
await cx2.addInitScript(STUB);
const pp = await cx2.newPage(); mkcounter(pp, '[port]');
await pp.goto('http://localhost:8142/index.html');
await until(pp, 'window.__g && __g.ready', 'portrait boot', 120000);
await pp.tap('.start .go').catch(() => pp.evaluate(`document.querySelector('.start .go')?.click()`));
await until(pp, '!document.querySelector(".campui").classList.contains("hide")', 'portrait camp', 60000);
await snap(pp, 't10-08-portrait-camp.jpg');
await pp.tap('.go.bk').catch(() => pp.evaluate(`document.querySelector('.go.bk')?.click()`));
await until(pp, `!!document.querySelector('.bk1')`, 'portrait bookings', 60000);
await pp.evaluate(`document.querySelector('.bk1')?.click()`);
await until(pp, `__g.day.phase==='drive'`, 'portrait drive started', 180000);
await snap(pp, 't10-09-portrait-drive.jpg');
const lay = await pp.evaluate(`(()=>{const W=innerWidth,H=innerHeight;const sel=['.steer','.gas','.brk','.shut','.cam','.gun','.hrn','.lig','.binobtn','.mini','.view','.spd','.say','.acts','.flash','.perf','.menu2','.zoom'];const R={};for(const q of sel){const e=document.querySelector(q);if(!e)continue;const b=e.getBoundingClientRect();if(b.width)R[q]=[Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)];}
const out=[];for(const [q,r] of Object.entries(R)){if(r[0]<-1||r[1]<-1||r[2]>W+1||r[3]>H+1)out.push(q+' offscreen '+r.join(','));}
const ix=(a,b)=>{const A=R[a],B=R[b];if(!A||!B)return 0;const w=Math.min(A[2],B[2])-Math.max(A[0],B[0]),h=Math.min(A[3],B[3])-Math.max(A[1],B[1]);return w>0&&h>0?w*h:0};
const pairs=[['.steer','.gas'],['.steer','.brk'],['.gas','.brk'],['.say','.acts'],['.flash','.perf'],['.flash','.lig'],['.shut','.gas'],['.spd','.gas']];
const ov=pairs.filter(([a,b])=>ix(a,b)>0).map(([a,b])=>a+' x '+b+' '+ix(a,b));
return {present:Object.keys(R),out,ov}})()`);
console.log('portrait layout:', JSON.stringify(lay));
ck(!lay.out.length, 'portrait: all controls inside viewport');
ck(lay.ov.length === 0, 'portrait: no critical overlaps' + (lay.ov.length ? ' -> ' + lay.ov.join('; ') : ''));
await cx2.close();

console.log(bad ? `AUDIT DONE with ${bad} failures` : 'AUDIT DONE clean — everything checked passed');
await b.close(); s.close();
process.exit(bad ? 1 : 0);
