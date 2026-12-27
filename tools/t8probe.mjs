// Turn-8 verification: speed caps, binocular polish/range/LoS, radio-caption vs Take-it geometry,
// corner toasts, jeep upgrades, Five Days campaign (days 1, 3, 5 end-to-end).
// node tools/t8probe.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', (process.env.SITE || 'dist') + '/']], 8139), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
const settleN = `for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0});`;
async function mkpage(vp, mobile = false) {
  const cx = await b.newContext({viewport: vp, hasTouch: mobile, isMobile: mobile});
  await cx.addInitScript(STUB);
  const p = await cx.newPage();
  p.on('pageerror', e => { bad++; console.log('[pageerror]', (e.stack || e.message).slice(0, 300)); });
  p.on('console', m => { if (m.type() === 'error') { bad++; console.log('[console]', m.text().slice(0, 220)); } });
  return p;
}
const G = p => f => p.evaluate(f);
const wait = p => ms => p.waitForTimeout(ms);
const until = async (p, f, n, t = 30000) => { const ok = await p.waitForFunction(f, null, {timeout: t, polling: 250}).then(() => true).catch(() => false); console.log(ok ? 'OK  ' : 'MISS', n); return ok; };
const snap = async (p, path) => { await G(p)('__g.want=6'); await p.waitForFunction('__g.want===0', null, {timeout: 60000, polling: 300}).catch(() => {}); await p.screenshot({path, type: 'jpeg', quality: 88, timeout: 90000}); console.log('snap', path); };
const rects = p => G(p)(`(()=>{const r=q=>{const e=document.querySelector(q);if(!e)return null;const b=e.getBoundingClientRect();return b.width?[Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]:null};const ix=(a,c)=>{if(!a||!c)return 0;const w=Math.min(a[2],c[2])-Math.max(a[0],c[0]),h=Math.min(a[3],c[3])-Math.max(a[1],c[1]);return w>0&&h>0?w*h:0};const say=r('.say'),acts=r('.acts'),spd=r('.spd'),fla=r('.flash'),btn=r('.acts button');return {say,acts,spd,flash:fla,btn,perf:r('.perf'),lig:r('.lig'),bino:r('.binobtn'),menu:r('.menu'),mini:r('.mini'),xSayActs:ix(say,acts),xSayBtn:ix(say,btn),xSaySpd:ix(say,spd),xFPerf:ix(fla,r('.perf')),xFLig:ix(fla,r('.lig')),xFBino:ix(fla,r('.binobtn')),xFMenu:ix(fla,r('.menu')),xFMini:ix(fla,r('.mini')),xFSpd:ix(fla,r('.spd')),xFSay:ix(fla,say)}})()`);

// ---------------- landscape ----------------
const p = await mkpage({width: 1024, height: 768});
await p.goto('http://localhost:8139/index.html');
await until(p, 'window.__g && __g.ready', 'boot landscape');
await G(p)(`document.querySelector('.start .go')?.click()`);
await until(p, '!document.querySelector(".campui").classList.contains("hide") || __g.day.phase==="drive"', 'camp ui');
await G(p)('__g.day.alone(null)');
await until(p, '__g.day.phase==="drive"', 'solo drive');

// (a) speed caps by deterministic stepping
const park0 = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}return cp.slice(0,2).join(',')})()`);
console.log('park', park0);
for (const h of [0, Math.PI / 2, Math.PI, -Math.PI / 2]) {
  const r = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],${h});${settleN}const S={};let m=0;for(let i=1;i<=1800;i++){__g.car.update(1/60,{steer:0,gas:1,brake:0});m=Math.max(m,__g.car.speed);if(i%300===0)S['s'+i/300]=+__g.car.speed.toFixed(2)}return {h:${h.toFixed(2)},max:+m.toFixed(2),kmh:+(m*3.6).toFixed(1),...S}})()`);
  console.log('fwd run', JSON.stringify(r), r.max >= 14.5 && r.max <= 17.4 ? 'OK cap' : 'CHECK cap');
}
const rev = await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],0);${settleN}for(let i=0;i<720;i++)__g.car.update(1/60,{steer:0,gas:0,brake:1});return {v:+__g.car.speed.toFixed(2),kmh:+(Math.abs(__g.car.speed)*3.6).toFixed(1),gear:__g.car.gear}})()`);
console.log('reverse', JSON.stringify(rev), (rev.v < -2.6 && rev.v > -4.6) ? 'OK rev cap' : 'FAIL rev cap');
await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],cp[2]);${settleN}})()`);

// (b) binoculars: gold button, driving controls hidden, 120 m cap + LoS
await G(p)(`document.querySelector('.binobtn')?.click()`);
await wait(p)(700);
const binoDom = await G(p)(`(()=>{const cs=q=>{const e=document.querySelector(q);return e?getComputedStyle(e).display:'gone'};const bb=document.querySelector('.binobtn');return {on:document.body.classList.contains('bino-on'),pressed:bb?.getAttribute('aria-pressed'),bg:getComputedStyle(bb).backgroundColor,steer:cs('.steer'),ped:cs('.ped'),hrn:cs('.hrn'),view:cs('.view'),spd:cs('.spd'),cam:cs('.cam'),binoVis:!document.querySelector('#bino').classList.contains('hide')}})()`);
console.log('bino DOM', JSON.stringify(binoDom));
console.log('bino gold+hide', binoDom.on && binoDom.pressed === 'true' && binoDom.bg === 'rgb(226, 169, 81)' && binoDom.steer === 'none' && binoDom.ped === 'none' && binoDom.hrn === 'none' && binoDom.view === 'none' && binoDom.cam !== 'none' ? 'OK' : 'FAIL');
await G(p)(`window.__pin=setInterval(()=>{const g=__g,c=g.cat;const dx=c.p[0]-g.car.p[0],dz=c.p[2]-g.car.p[2];g.binYaw=Math.atan2(dx,-dz);g.binPitch=Math.atan2((c.p[1]+.8)-(g.car.p[1]+2.4),Math.hypot(dx,dz))},120)`);
await G(p)(`(()=>{const g=__g,H=(x,z)=>g.r.w.height(x,z),x=g.car.p[0],z=g.car.p[2]-186;g.cat.p=[x,H(x,z),z];g.cat.holdP=[...g.cat.p];g.cat.mood='lie';g.cat.scanned=false;g.scans=0})()`);
await wait(p)(2600);
console.log('bino 186m label absent:', await G(p)(`!document.querySelector('#bino').textContent.includes('Tigress') ? 'OK none' : document.querySelector('#bino').textContent.match(/Tigress[^<]*/)?.[0]`));
await G(p)(`(()=>{const g=__g,H=(x,z)=>g.r.w.height(x,z),x=g.car.p[0],z=g.car.p[2]-70;g.cat.p=[x,H(x,z),z];g.cat.holdP=[...g.cat.p];g.cat.mood='lie';g.cat.scanned=false})()`);
await until(p, '__g.catScanT>0.15', 'cat scan dwell climbing at 70 m', 45000);
await G(p)(`__g.catScanT=0.49`);
await until(p, '__g.cat.scanned', 'cat studied at 70 m via bino', 45000);
console.log('bino 70m label:', await G(p)(`document.querySelector('#bino').textContent.replace(/\\s+/g,' ').match(/Tigress[^<]*/)?.[0]`));
await snap(p, '/home/user/ranbagh/screenshots/t8-bino.jpg');
await G(p)(`clearInterval(window.__pin);__g.cat.holdP=null;document.querySelector('.binobtn')?.click()`);

// (c) radio caption vs Take it / speedo (landscape)
await G(p)(`(()=>{__g.day.actions('call',[['Take it: free a trapped deer',()=>{}],['Not now',()=>{}]]);__g.day.say('radio','Forest office to the jeep. A deer is caught in a wire near the north ford and the light is going fast. Take it if you can, slowly.')})()`);
await wait(p)(1600);
const r1 = await rects(p);
console.log('acts landscape', JSON.stringify(r1));
console.log('say clear of buttons+spd:', r1.xSayActs === 0 && r1.xSayBtn === 0 && r1.xSaySpd === 0 ? 'OK' : 'FAIL');
console.log('button clickable:', await G(p)(`(()=>{const b=document.querySelector('.acts button');const r=b.getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===b||b.contains(e)?'OK':'FAIL '+(e?.className||e?.tagName)})()`));
await snap(p, '/home/user/ranbagh/screenshots/t8-acts.jpg');
await G(p)(`__g.day.actions('call',null);__g.day.queue.length=0;__g.day.sayT=0;document.querySelector('.say')?.classList.remove('on')`);

// (d) corner toast (landscape)
await G(p)(`__g.day.flash('You are now a Friend of the forest','The department will now sell you a hunting licence for crop raiders.',60)`);
await wait(p)(700);
const r2 = await rects(p);
console.log('toast landscape', JSON.stringify(r2.flash), 'overlaps perf/lig/bino/menu/mini/spd:', r2.xFPerf, r2.xFLig, r2.xFBino, r2.xFMenu, r2.xFMini, r2.xFSpd);
console.log('toast clear:', r2.xFPerf === 0 && r2.xFLig === 0 && r2.xFBino === 0 && r2.xFMenu === 0 && r2.xFMini === 0 && r2.xFSpd === 0 ? 'OK' : 'FAIL');
await snap(p, '/home/user/ranbagh/screenshots/t8-toast.jpg');
await G(p)(`__g.day.flashT=0.01`); await wait(p)(400);

// (e) upgrades
const upg = await G(p)(`(()=>{const g=__g,D=g.day;D.s.money=999999;const r={};for(const u of ['tyres','spot','quiet','lens'])r[u]=D.buy(u);return {...r,mud:g.car.mud,grip:g.car.grip,spot:g.r.spot,quiet:g.cat.quiet}})()`);
console.log('upgrades', JSON.stringify(upg));
const money0 = await G(p)('__g.day.s.money');
await G(p)(`__g.photo('data:,',{title:'T',note:'N',price:1000,parts:[],kind:'',q:.5,fam:null},'')`);
console.log('lens payout delta (expect 1250):', (await G(p)('__g.day.s.money')) - money0);
await G(p)('__g.close()');

// (f) campaign day 1
await G(p)(`__g.day.camp()`);
await wait(p)(600);
console.log('camp Five Days button:', await G(p)(`document.querySelector('.campui .cm')?.textContent`));
const money1 = await G(p)('__g.day.s.money');
await G(p)(`document.querySelector('.campui .cm')?.click()`);
await until(p, '__g.campaign.active && __g.day.phase==="drive"', 'campaign day1 active', 30000);
console.log('day1 goal:', await G(p)(`JSON.stringify(__g.day.goal())`));
await G(p)(`window.__ele=(()=>{const w=__g.r.w.j.water;return __g.wild.fam.filter(f=>f.kind==='elephant').sort((a,b)=>Math.hypot(a.home[0]-w.x,a.home[1]-w.z)-Math.hypot(b.home[0]-w.x,b.home[1]-w.z))[0]})()`);
await G(p)(`(()=>{const f=__ele,g=__g;g.car.park(f.at[0]+38,f.at[1]+26,Math.atan2(f.at[0]-(f.at[0]+38),-(f.at[1]-(f.at[1]+26))));for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0})})()`);
await until(p, `__g.day.goal()?.[1].includes('binoculars')`, 'day1 stage1 glass', 15000);
await G(p)(`__g.wild.fam.filter(f=>f.kind==='elephant').forEach(f=>{f.m[0].scanned=true})`);
await until(p, `__g.day.goal()?.[1].includes('Photograph')`, 'day1 stage2 photograph', 10000);
await G(p)(`__g.campaign.onPhoto({kind:'elephant',q:.8})`);
await until(p, `__g.day.goal()?.[1].includes('Back to camp')`, 'day1 stage3 return', 10000);
await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],cp[2]);for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0})})()`);
await until(p, `document.querySelector('.card h2')?.textContent.includes('done')`, 'day1 complete card', 15000);
console.log('day1 money delta (expect >=3000):', (await G(p)('__g.day.s.money')) - money1);
await snap(p, '/home/user/ranbagh/screenshots/t8-day1done.jpg');
await G(p)('__g.close()');

// (g) campaign day 3 elephant wait
await G(p)(`__g.day.camp()`);
await until(p, '!__g.campaign.active', 'campaign cleaned before day3', 15000);
await G(p)(`__g.campaign.start(3)`);
await until(p, '__g.campaign.active && __g.day.phase==="drive" && __g.wild.fam.some(f=>f.mode==="held")', 'day3 active, elephant held', 30000);
await G(p)(`(()=>{const f=__g.wild.fam.find(q=>q.mode==='held'),g=__g;if(!f)return 'none';g.car.park(f.at[0]+22,f.at[1]+10,Math.atan2(f.at[0]-(f.at[0]+22),-(f.at[1]-(f.at[1]+10))));window.__ele3=f;for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0})})()`);
await until(p, `__g.day.goal()?.[1].includes('wire') || __g.day.goal()?.[1].includes('deer')`, 'day3 waited out elephant', 20000);
console.log('day3 goal after wait:', await G(p)(`JSON.stringify(__g.day.goal())`));
await G(p)(`__g.day.camp()`);
await until(p, '!__g.campaign.active', 'day3 cleaned up at camp', 10000);

// (h) campaign day 5 completion card
await G(p)(`(()=>{__g.day.s.book.tigress={n:1,best:6000,q:.9,img:''};__g.day.bankPut('tigress','data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=');__g.day.s.book.elephant={n:2,best:4200,q:.8,img:''};__g.day.bankPut('elephant','data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=')})()`);
await G(p)(`__g.campaign.start(5)`);
await until(p, '__g.campaign.active && __g.day.phase==="drive"', 'day5 active', 30000);
console.log('day5 goal0:', await G(p)(`JSON.stringify(__g.day.goal())`));
await G(p)(`(()=>{const g=__g,c=g.cat;g.car.park(c.p[0]+34,c.p[2]+26,Math.atan2(c.p[0]-(c.p[0]+34),-(c.p[2]-(c.p[2]+26))));for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0})})()`);
await until(p, `__g.day.goal()?.[1].includes('binoculars')`, 'day5 stage1 glass', 15000);
await G(p)(`__g.cat.scanned=true`);
await until(p, `__g.day.goal()?.[1].includes('cover shot')`, 'day5 stage2 night shot', 10000);
console.log('day5 night+lights:', await G(p)(`JSON.stringify({night:__g.night,lights:__g.lights})`));
await G(p)(`__g.cat.mood='lie';__g.campaign.onPhoto({kind:'tigress',q:.92})`);
await until(p, `__g.day.goal()?.[1].includes('Back to camp')`, 'day5 stage3 return', 10000);
await G(p)(`(()=>{const cp=__g.r.w.j.camp.park;__g.car.park(cp[0],cp[1],cp[2]);for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0})})()`);
await until(p, `document.querySelector('.card h2')?.textContent.includes('complete')`, 'completion card', 15000);
console.log('completion card text:', await G(p)(`document.querySelector('.card')?.textContent.replace(/\\s+/g,' ').slice(0,320)`));
console.log('completion shots:', await G(p)(`document.querySelectorAll('.card .arc img').length`));
await snap(p, '/home/user/ranbagh/screenshots/t8-complete.jpg');
await G(p)('__g.close()');
await p.close();

// ---------------- portrait ----------------
const p2 = await mkpage({width: 420, height: 800}, true);
await p2.goto('http://localhost:8139/index.html');
await until(p2, 'window.__g && __g.ready', 'boot portrait');
await G(p2)(`document.querySelector('.start .go')?.click()`);
await until(p2, '!document.querySelector(".campui").classList.contains("hide") || __g.day.phase==="drive"', 'camp ui portrait');
await G(p2)('__g.day.alone(null)');
await until(p2, '__g.day.phase==="drive"', 'solo drive portrait');
await G(p2)(`(()=>{__g.day.actions('call',[['Take it: free a trapped deer',()=>{}],['Not now',()=>{}]]);__g.day.say('radio','Forest office to the jeep. A deer is caught in a wire near the north ford and the light is going fast. Take it if you can, slowly.')})()`);
await wait(p2)(1600);
const rp = await rects(p2);
console.log('acts portrait', JSON.stringify(rp));
console.log('portrait say clear:', rp.xSayActs === 0 && rp.xSayBtn === 0 && rp.xSaySpd === 0 ? 'OK' : 'FAIL');
console.log('portrait button clickable:', await G(p2)(`(()=>{const b=document.querySelector('.acts button');const r=b.getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===b||b.contains(e)?'OK':'FAIL '+(e?.className||e?.tagName)})()`));
await snap(p2, '/home/user/ranbagh/screenshots/t8-acts-portrait.jpg');
await G(p2)(`__g.day.actions('call',null);__g.day.queue.length=0;__g.day.sayT=0;document.querySelector('.say')?.classList.remove('on')`);
await G(p2)(`__g.day.flash('You are now a Friend of the forest','The department will now sell you a hunting licence for crop raiders.',60)`);
await wait(p2)(700);
const rp2 = await rects(p2);
console.log('toast portrait', JSON.stringify(rp2.flash), 'overlaps perf/lig/bino/menu/mini/spd/say:', rp2.xFPerf, rp2.xFLig, rp2.xFBino, rp2.xFMenu, rp2.xFMini, rp2.xFSpd, rp2.xFSay);
console.log('portrait toast clear:', rp2.xFPerf === 0 && rp2.xFLig === 0 && rp2.xFBino === 0 && rp2.xFMenu === 0 && rp2.xFMini === 0 && rp2.xFSpd === 0 && rp2.xFSay === 0 ? 'OK' : 'FAIL');
await snap(p2, '/home/user/ranbagh/screenshots/t8-toast-portrait.jpg');
await G(p2)(`__g.day.flashT=0.01`);
await p2.close();

console.log('pageerrors/console errors:', bad);
await b.close(); s.close();
process.exit(bad ? 1 : 0);
