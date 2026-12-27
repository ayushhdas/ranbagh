// Opens FBX files in headless Chromium: import {open} from './fbx.mjs'
import {launch} from './browser.mjs';import {serve} from './static.mjs';
export async function open(port=8099){const s=await serve([['/nm/','node_modules/'],['/fbx/','/var/tmp/r/rb/raw/'],['/','tools/']],port),b=await launch(),p=await b.newPage();p.on('pageerror',e=>console.log('[e]',e.message.slice(0,300)));await p.goto(`http://localhost:${port}/fbx.html`);await p.waitForFunction('window.ready',null,{timeout:15000});return{p,close:async()=>{await b.close();s.close()}}}
if(process.argv[1].endsWith('fbx.mjs')&&process.argv[2]){const{p,close}=await open();for(const f of process.argv.slice(2))console.log(f,JSON.stringify(await p.evaluate(f=>window.info(f),f)).slice(0,2600));await close()}
