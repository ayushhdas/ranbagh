// Transfers the leopard's walk and rest movements onto the tiger skeleton and writes raw frames for pack_tiger.py
import {launch} from './browser.mjs'; import {serve} from './static.mjs'; import fs from 'fs';
const O='/var/tmp/r/work/';const s=await serve([['/nm/','node_modules/'],['/glb/','/var/tmp/r/an/'],['/','tools/']],8097);const b=await launch();const p=await b.newPage();p.on('pageerror',e=>console.log('[e]',e.message));await p.goto('http://localhost:8097/retarget.html');await p.waitForFunction('window.ready',null,{timeout:15000});
const m=await p.evaluate(()=>window.tigerMesh());fs.writeFileSync(O+'tiger_map.png',Buffer.from(m.map.split(',')[1],'base64'));delete m.map;const C={};
C.run=await p.evaluate(()=>window.native(30));for(const[k,f]of[['walk','leoWalk'],['rest','leoIdle'],['idle2','leoIdle2']]){try{C[k]=await p.evaluate(f=>window.retarget(f,30),f);console.log(k,C[k].dur,JSON.stringify(C[k].info))}catch(e){console.log(k,e.message.slice(0,200))}}
fs.writeFileSync(O+'tiger.json',JSON.stringify({m,C}));console.log(m.names.length,m.pos.length/3,m.idx.length/3,m.flip,Object.entries(C).map(([k,c])=>k+c.frames.length).join());await b.close();s.close();
