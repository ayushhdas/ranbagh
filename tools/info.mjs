import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s=await serve([['/nm/','node_modules/'],['/glb/',process.env.GLB],['/','tools/']],8098); const b=await launch(); const p=await b.newPage(); p.on('pageerror',e=>console.log('[e]',e.message));
for(const f of process.argv.slice(2)){ await p.goto('http://localhost:8098/preview.html'); await p.waitForFunction('window.ready',null,{timeout:15000}); try{console.log(f,JSON.stringify(await p.evaluate(u=>window.info(u),'/glb/'+f)));}catch(e){console.log('ERR',f,e.message.slice(0,200))} }
await b.close(); s.close();
