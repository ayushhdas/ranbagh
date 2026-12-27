// Car acceleration timeline measurement (deterministic stepping, dist build).
// node tools/t11tune.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8153), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
const cx = await b.newContext({viewport: {width: 1024, height: 768}});
await cx.addInitScript(STUB);
const p = await cx.newPage();
p.on('pageerror', e => console.log('[pageerror]', (e.stack || e.message).slice(0, 250)));
await p.goto('http://localhost:8153/index.html');
await p.waitForFunction('window.__g && __g.ready', null, {timeout: 180000, polling: 400}).then(() => console.log('OK boot')).catch(() => console.log('FAIL boot'));
const res = await p.evaluate(`(()=>{ const car=__g.car; const cp=__g.r.w.j.camp.park;
function run(label, setup, inp, secs){
  setup(); let vmax=0; const marks=[0.5,1,2,3,4,6,8,10,14,20]; const prof={}; const hits={};
  const need={t10:2.78,t25:6.94,t40:11.11,t50:13.89,t55:15.28};
  const n=Math.round(secs*60);
  for(let i=0;i<n;i++){ car.update(1/60,inp); const t=(i+1)/60, v=car.speed;
    if(Math.abs(v)>vmax) vmax=Math.abs(v);
    for(const m of marks) if(!prof[m] && t>=m) prof[m]=+(v*3.6).toFixed(1);
    for(const k in need) if(hits[k]===undefined && ((inp.gas>0&&v>=need[k])||(inp.brake>0&&v<=-need[k]))) hits[k]=+t.toFixed(2);
  }
  return {label, prof, hits, vmaxKmh:+(vmax*3.6).toFixed(1), endKmh:+(car.speed*3.6).toFixed(1), gear:car.gear, rough:+car.rough.toFixed(2)};
}
const out=[];
out.push(run('camp gas1 30s', ()=>car.park(cp[0],cp[1],cp[2]), {steer:0,gas:1,brake:0}, 30));
out.push(run('camp gas.6 30s', ()=>car.park(cp[0],cp[1],cp[2]), {steer:0,gas:.6,brake:0}, 30));
out.push(run('camp gas.35 20s', ()=>car.park(cp[0],cp[1],cp[2]), {steer:0,gas:.35,brake:0}, 20));
out.push(run('track200 gas1 60s', ()=>car.place(200), {steer:0,gas:1,brake:0}, 60));
out.push(run('reverse brake1 15s', ()=>car.park(cp[0],cp[1],cp[2]), {steer:0,gas:0,brake:1}, 15));
return out; })()`);
for (const r of res) console.log('RUN', JSON.stringify(r));
await cx.close(); await b.close(); s.close();
console.log('DONE');
