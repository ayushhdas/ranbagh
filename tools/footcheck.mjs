// Turn-7 verification: reverse gear, binoculars from the jeep, Northern Alarm expedition (no on-foot),
// guest wishes, IndexedDB camp-wall photos, forward headlights, clean driving HUD.
// node tools/footcheck.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', (process.env.SITE || 'dist') + '/']], 8137), b = await launch();
const cx = await b.newContext({viewport: {width: 900, height: 560}});
await cx.addInitScript("{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}");
const p = await cx.newPage(); let bad = 0;
p.on('pageerror', e => { bad++; console.log('[pageerror]', (e.stack || e.message).slice(0, 300)); });
const G = f => p.evaluate(f), wait = ms => p.waitForTimeout(ms);
const until = async (f, n, t = 45000) => { const ok = await p.waitForFunction(f, null, {timeout: t, polling: 250}).then(() => true).catch(() => false); console.log(ok ? 'OK  ' : 'MISS', n); return ok; };
const click = async q => { await G(`document.querySelector(${JSON.stringify(q)})?.click()`); };
const snap = async path => { await G('__g.want=5'); await p.waitForFunction('__g.want===0', null, {timeout: 60000, polling: 300}).catch(() => {}); await p.screenshot({path, type: 'jpeg', quality: 88, timeout: 90000}); console.log('snap', path); };
const goalHas = txt => `(()=>{const l=__g.day.jobs.live;return l?l.goal()[1].includes(${JSON.stringify(txt)}):false})()`;
const settleN = `for(let i=0;i<40;i++)__g.car.update(1/60,{steer:0,gas:0,brake:0});`;
await p.goto('http://localhost:8137/index.html');
await until('window.__g && __g.ready', 'boot');
await click('.start .go'); await until('!document.querySelector(".campui").classList.contains("hide") || __g.day.phase==="drive"', 'camp ui'); await G('__g.day.alone(null)'); await until('__g.day.phase==="drive"', 'solo drive');
// --- (a) reverse: hold S from a standstill, the jeep must roll backwards
await G(`(()=>{const g=__g;g.car.park(120,-90,Math.PI/2);${settleN}})()`);
await p.keyboard.down('KeyS');
const rev = await p.waitForFunction('__g.car.speed < -1.2', null, {timeout: 40000, polling: 200}).then(() => true).catch(() => false);
console.log(rev ? 'OK  ' : 'MISS', 'reverse rolls back, speed', await G('__g.car.speed.toFixed(2)'), 'gear', await G('__g.car.gear'));
await p.keyboard.up('KeyS');
await G(`for(let i=0;i<50;i++)__g.car.update(1/60,{steer:0,gas:1,brake:0})`); // gas in reverse gear = brake pedal: stop
console.log('stopped after reverse, speed', await G('__g.car.speed.toFixed(2)'));
// --- (b) on-foot mode is gone, binoculars live in the drive HUD
console.log('exitJeep gone', await G("typeof __g.exitJeep==='undefined'"), '| onFoot gone', await G("typeof __g.onFoot==='undefined'"), '| footui gone', await G("!document.querySelector('.footui')"), '| exit btn gone', await G("!document.querySelector('.exit')"), '| binobtn', await G("!!document.querySelector('.binobtn')"));
// --- (c) expedition from the jeep: park, glass her (B), photograph her at ease, back to camp
const exp = await G(`(()=>{const g=__g,J=g.day.jobs;let j=null;for(let i=0;i<300&&!j;i++)j=J.constructor.make('expedition',J);if(!j)return 'nojob';J.take(j);window.__site=j.at;const H=(x,z)=>g.r.w.height(x,z);g.cat.p=[j.at[0],H(j.at[0],j.at[1]),j.at[1]];g.cat.mood='lie';g.cat.scanned=false;g.car.park(j.at[0]+17,j.at[1]+12,Math.atan2(j.at[0]-(j.at[0]+17),-(j.at[0+1]-(j.at[1]+12))));${settleN}g.cam.set('chase',g.car);g.cam.fresh=true;return j.title+' @ '+j.at.map(v=>Math.round(v)).join(',')})()`);
console.log('expedition', exp);
const pin = `window.__pin=setInterval(()=>{const g=__g,c=g.cat;[ax2,az2]=window.__site;const H=(x,z)=>g.r.w.height(x,z);c.p=[ax2,H(ax2,az2),az2];if(c.mood!=='flee')c.mood='lie';const dx=ax2-g.car.p[0],dz=az2-g.car.p[2];g.binYaw=Math.atan2(dx,-dz);g.binPitch=Math.atan2((H(ax2,az2)+.8)-(g.car.p[1]+2.4),Math.hypot(dx,dz))},120)`;
await G(pin.replace('[ax2,az2]', 'const [ax2,az2]'));
await until(goalHas('binoculars'), 'phase1 glass her (parked <55 m)', 20000);
await G(`__g.car.park(__g.car.p[0],__g.car.p[2],__g.car.heading); ${settleN}`);
await click('.binobtn');
await until('__g.cat.scanned', 'cat studied via jeep binoculars', 40000);
console.log('scans', await G('__g.scans'), '| bino labels', await G(`document.querySelector('#bino')?.textContent.trim().replace(/\s+/g,' ').slice(0,180)`));
await snap('/home/user/ranbagh/screenshots/jeep-bino.jpg');
await G(`(()=>{clearInterval(window.__pin)})()`); await click('.binobtn');
await until(goalHas('picture at ease'), 'phase2 photograph her', 20000);
// photo from the photo-mode lens, tiger resting at the anchor
await G(`(()=>{const g=__g,c=g.cat,H=(x,z)=>g.r.w.height(x,z);c.p=[window.__site[0],H(window.__site[0],window.__site[1]),window.__site[1]];c.mood='lie';g.mode('photo');const dx=c.p[0]-g.car.p[0],dz=c.p[2]-g.car.p[2];g.cam.yaw=Math.atan2(dx,-dz);g.cam.pitch=-.03;g.reload=0})()`);
await wait(900);
await G(`__g.shoot()`);
await until('__g.lastShot!==null', 'photo grabbed', 30000);
await until(`document.querySelector('.card img')`, 'photo card', 30000);
console.log('lastShot', await G('__g.lastShot?JSON.stringify({t:__g.lastShot.title,k:__g.lastShot.kind,q:+__g.lastShot.q.toFixed(2),price:__g.lastShot.price,parts:__g.lastShot.parts.map(p=>p[0])}):"null"'));
console.log('book', await G('JSON.stringify(__g.day.s.book.tigress?{beh:__g.day.s.book.tigress.beh,stars:__g.day.s.book.tigress.stars,q:+__g.day.s.book.tigress.q.toFixed(2),img:__g.day.s.book.tigress.img?"LS":"bank"}:null)'));
// IndexedDB: the picture lives in the bank, not in localStorage
console.log('bank has tigress', await G(`__g.day.bank.has('tigress')`), '| idb keys', await G(`new Promise(res=>{const rq=indexedDB.open('ranbagh',1);rq.onsuccess=()=>{const db=rq.result;const gx=db.transaction('wall').objectStore('wall').getAllKeys();gx.onsuccess=()=>res(JSON.stringify(gx.result))};rq.onerror=()=>res('err')})`));
await G(`[...document.querySelectorAll('.card .row button')].find(b=>b.textContent.includes('Keep'))?.click()`); await wait(600);
await until(`!document.querySelector('.card')`, 'photo card closed', 15000);
await until(goalHas('Back to camp'), 'phase3 return', 20000);
// return & conclude
const money0 = await G('__g.day.s.money');
await G(`(()=>{const g=__g,cp=g.r.w.j.camp.park;g.cam.set('chase',g.car);g.car.park(cp[0],cp[1],0);${settleN}})()`);
await until('!__g.day.jobs.live', 'expedition concluded', 30000);
console.log('done list', await G('JSON.stringify(__g.day.jobs.done)'), 'money delta', (await G('__g.day.s.money')) - money0);
// --- (d) guest wishes still resolve on the jeep-based loop
const clearJob = `(()=>{const J=__g.day.jobs;if(J.job){try{J.live&&J.live.end&&J.live.end()}catch(e){}J.job=null;J.live=null}})()`;
await G(clearJob);
const mkExp = `let j=null;for(let i=0;i<300&&!j;i++)j=J.constructor.make('expedition',J);if(!j)return 'nojob';J.take(j);`;
const wish1 = await G(`(()=>{const g=__g,D=g.day,J=D.jobs,P=D.constructor.parties;const q=P.find(p=>p.who.length===1)||P[0];D.party=q;D.joy=50;D.wishLine='';${mkExp}g.scans+=1;const c=g.cat,H=(x,z)=>g.r.w.height(x,z);c.p=[j.at[0],H(j.at[0],j.at[1]),j.at[1]];c.mood='lie';c.scanned=true;J.live.photo({kind:'tigress',q:.5,price:2500});const cp=g.r.w.j.camp.park;g.car.park(cp[0],cp[1],0);return 'Ken arch setup'})()`);
console.log('wish setup 1', wish1);
await wait(1000); await until('!__g.day.jobs.live', 'wish expedition 1 concluded', 30000);
console.log('wish1', await G(`JSON.stringify({line:__g.day.wishLine,joy:Math.round(__g.day.joy),done:__g.day.jobs.done.map(d=>d.title+':'+d.pay)})`));
await snap('/home/user/ranbagh/screenshots/jeep-wish.jpg');
await G(clearJob);
const wish2 = await G(`(()=>{const g=__g,D=g.day,J=D.jobs,P=D.constructor.parties;const q=P.find(p=>p.who.length===2)||P.find(p=>p.who.some(w=>w.camera))||P[0];D.party=q;D.joy=50;D.wishLine='';${mkExp}const c=g.cat,H=(x,z)=>g.r.w.height(x,z);c.p=[j.at[0],H(j.at[0],j.at[1]),j.at[1]];c.mood='lie';c.scanned=true;J.live.photo({kind:'tigress',q:.5,price:2500});const cp=g.r.w.j.camp.park;g.car.park(cp[0],cp[1],0);return 'Linds arch setup'})()`);
console.log('wish setup 2', wish2);
await wait(1000); await until('!__g.day.jobs.live', 'wish expedition 2 concluded', 30000);
console.log('wish2', await G(`JSON.stringify({line:__g.day.wishLine,joy:Math.round(__g.day.joy)})`));
await G('__g.day.party=null');
// --- (e) the wall photo survives a reload (IndexedDB, not localStorage)
await p.reload({waitUntil: 'load'});
await until('window.__g && __g.ready', 'reboot');
await until(`__g.day.bank.has('tigress')`, 'wall photo survived reload via IndexedDB', 30000);
console.log('save img after reload', await G(`__g.day.s.book.tigress?(__g.day.s.book.tigress.img?'IN-LS':'empty'):'none'`), '| ls bytes', await G(`(localStorage.getItem('rb.save')||'').length`));
await click('.start .go'); await wait(900); await G('__g.day.alone(null)'); await until('__g.day.phase==="drive"', 'drive again');
// --- (f) mobile portrait: clean drive HUD, Binoculars button on screen (DOM geometry; day page shot guarded)
await p.setViewportSize({width: 420, height: 800}); await wait(900);
await G(`(()=>{const g=__g;g.car.park(120,-90,Math.PI/2);${settleN}g.cam.set('chase',g.car);g.cam.fresh=true})()`);
await wait(700);
console.log('mobile binobtn', await G(`(()=>{const e=document.querySelector('.binobtn');if(!e)return 'absent';const r=e.getBoundingClientRect();return Math.round(r.x)+'x'+Math.round(r.y)+' '+Math.round(r.width)+'x'+Math.round(r.height)+' vis '+!!e.offsetParent})()`), '| footui', await G(`!!document.querySelector('.footui')`), '| exit', await G(`!!document.querySelector('.exit')`), '| drive vis', await G(`!document.querySelector('.drive').classList.contains('hide')`));
try { await snap('/home/user/ranbagh/screenshots/jeep-mobile.jpg'); } catch (e) { console.log('mobile snapfail (sandbox capture):', String(e).slice(0, 100)); }
console.log('pageerrors', bad);
await b.close(); s.close();
