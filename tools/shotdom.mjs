// Like shot.mjs but captures the full page (DOM cards/HUD over the canvas): node tools/shotdom.mjs <WxH> <scale> <frames> <name>:<js> ...
import {launch} from './browser.mjs';import {serve} from './static.mjs';import fs from 'fs';
const [,,out,scale,frames,...specs]=process.argv;const s=await serve([['/',(process.env.SITE||'dist')+'/']],8112);const b=await launch();const p=await b.newPage({viewport:{width:900,height:560}});
p.on('pageerror',e=>console.log('[pageerror]',e.message.slice(0,1500)));p.on('console',m=>{if(['error','warning'].includes(m.type()))console.log('['+m.type()+']',m.text().slice(0,1500))});
const t0=Date.now();await p.goto(`http://localhost:8112/index.html?manual&out=${out}&scale=${scale}${process.env.EXTRA||''}`);
const ok=await p.waitForFunction('window.__g&&(window.__g.ready||document.querySelector(".err"))',null,{timeout:90000}).catch(e=>console.log('timeout',e.message.slice(0,100)));void ok;
const er=await p.evaluate(()=>document.querySelector('.err')?.textContent);if(er){console.log(er.slice(0,3000));await b.close();s.close();process.exit(1)}console.log('ready',Date.now()-t0,'ms');
for(const q of specs){const i=q.indexOf(':'),n=q.slice(0,i),js=q.slice(i+1);const t=Date.now();
await p.evaluate(async([js,fr])=>{const g=window.__g;g.attract=false;g.r.fade=1;g.fixed=null;g.each=null;g.hold=0;g.drive=0;await (new Function('g','return (async()=>{'+js+'})()'))(g);if(!g.hold)for(let i=0;i<150;i++)g.car.update(1/60,{steer:0,gas:0,brake:0});g.cam.update(1/60,g.car,0,0,0,true,800);g.cam.fresh=true;g.r.reset=2;if(typeof g.fixed==='function')g.fixed();for(let i=0;i<fr;i++){g.t+=1/60;if(g.fixed)g.fixed();g.draw();g.cam.fresh=false;if(i%4==3)await new Promise(r=>setTimeout(r))}g.draw();},[js,+frames]);
await p.screenshot({path:`/home/user/scratch/${n}.jpg`,type:'jpeg',quality:90});console.log(n,Date.now()-t,'ms')}
await b.close();s.close();
