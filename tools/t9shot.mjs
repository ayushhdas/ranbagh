// Turn-9 proof shot: Settings card with the new Display sliders (brightness lifted).
// node tools/t9shot.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', 'dist/']], 8141), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
const cx = await b.newContext({viewport: {width: 1024, height: 768}});
await cx.addInitScript(STUB);
const p = await cx.newPage();
p.on('pageerror', e => console.log('[pageerror]', (e.stack || e.message).slice(0, 200)));
await p.goto('http://localhost:8141/index.html');
await p.waitForFunction('window.__g && __g.ready', null, {timeout: 120000, polling: 250});
await p.evaluate(`(()=>{ __g.settings(); const el=document.querySelector('.dsl[data-k="b"]'); el.value='122'; el.dispatchEvent(new Event('input',{bubbles:true})); const el2=document.querySelector('.dsl[data-k="s"]'); el2.value='118'; el2.dispatchEvent(new Event('input',{bubbles:true})); })()`);
await p.waitForTimeout(800);
await p.evaluate('__g.want=6');
await p.waitForFunction('__g.want===0', null, {timeout: 60000, polling: 300}).catch(() => console.log('want gate timeout'));
await p.screenshot({path: '/home/user/ranbagh/screenshots/t9-settings.jpg', type: 'jpeg', quality: 88, timeout: 90000});
console.log('shot1 saved');
await p.evaluate(`(()=>{ const c=document.querySelector('.card'); c.scrollTop=c.scrollHeight; })()`);
await p.waitForTimeout(500);
await p.screenshot({path: '/home/user/ranbagh/screenshots/t9-settings2.jpg', type: 'jpeg', quality: 88, timeout: 90000});
console.log('shot2 saved');
await b.close(); s.close();
