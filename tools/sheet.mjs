// node tools/sheet.mjs out.jpg cols '[{"f":"/glb/x.glb","t":"label",...opts}]'
import {launch} from './browser.mjs'; import {serve} from './static.mjs'; import sharp from 'sharp'; import fs from 'fs';
const [,,out,cols,spec]=process.argv; const items=JSON.parse(spec.startsWith('@')?fs.readFileSync(spec.slice(1)):spec);
const s=await serve([['/nm/','node_modules/'],['/glb/',process.env.GLB||'/tmp/a/glb/'],['/','tools/']],8099); const b=await launch(); const p=await b.newPage(); p.on('console',m=>console.log('[c]',m.text().slice(0,200))); p.on('pageerror',e=>console.log('[e]',e.message));
const go=async()=>{await p.goto("http://localhost:8099/preview.html"); await p.waitForFunction("window.ready",null,{timeout:15000});}; await go(); let last="";
const W=items[0].w||360,H=items[0].h||270,C=+cols; const comps=[];
for(let i=0;i<items.length;i++){ const o=items[i]; try{ if(last&&last!==o.f) await go(); last=o.f; const r=await p.evaluate(([f,o])=>window.shot(f,o),[o.f,o]); console.log(o.t||o.f,r.size.join('x'),'min',r.min.join(','),'tris',r.tris); const x=(i%C)*W,y=((i/C)|0)*H; comps.push({input:Buffer.from(r.url.split(',')[1],'base64'),left:x,top:y},{input:Buffer.from(`<svg width="${W}" height="20"><text x="4" y="15" font-size="13" fill="#ff0" stroke="#000" stroke-width=".4">${o.t||o.f}</text></svg>`),left:x,top:y}); }catch(e){console.log('ERR',o.f,e.message.slice(0,200))} }
await sharp({create:{width:W*C,height:H*Math.ceil(items.length/C),channels:3,background:'#222'}}).composite(comps).jpeg({quality:85}).toFile(out); await b.close(); s.close();
