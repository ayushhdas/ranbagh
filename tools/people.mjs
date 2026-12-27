// Reads people and movements out of the Rocketbox FBX files: node tools/people.mjs mesh|clip <file> ...   (writes $RAW/work/ppl/*.json)
import {open} from './fbx.mjs';import fs from 'fs';
const O='/var/tmp/r/work/ppl/';fs.mkdirSync(O,{recursive:true});const [,,k,...L]=process.argv;const{p,close}=await open(8098);
for(const f of L){const n=f.replace(/(\.max)?\.fbx$/,'');const r=k==='mesh'?await p.evaluate(f=>window.mesh(f),f):await p.evaluate(f=>window.clip(f,/walk/.test(f)?30:15,/walk/.test(f)?300:260),f);fs.writeFileSync(O+n+'.json',JSON.stringify(r));console.log(n,k==='mesh'?r.out.map(o=>[o.name,o.pos.length/9,o.mats.join('/')].join(':')).join(' ')+' bones '+r.bones.length:r.dur.toFixed(1)+' s '+r.names.length+' bones')}
await close();
