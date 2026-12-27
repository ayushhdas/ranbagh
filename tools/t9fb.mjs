// Turn-9 shader fallback: force the Adreno-style grass vertex-shader failure.
// Page A breaks only the full grass VS (uCtl+uSoil) -> simple fallback must engage.
// Page B breaks every grass placement VS (gl_InstanceID/uN) -> grass skipped, boot lives.
// node tools/t9fb.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', (process.env.SITE || 'dist') + '/']], 8140), b = await launch();
const STUB = "{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}";
let bad = 0;
async function mkpage(vp, breakSrc) {
  const cx = await b.newContext({viewport: vp});
  await cx.addInitScript(STUB);
  await cx.addInitScript(`const patch = C => { const oc = C.prototype.compileShader; C.prototype.compileShader = function(sh) { try { const src = this.getShaderSource(sh) || ''; if (${breakSrc}) this.shaderSource(sh, 'void main(){ this is not glsl }'); } catch (e) {} oc.call(this, sh); }; }; patch(WebGL2RenderingContext); patch(WebGLRenderingContext);`);
  const p = await cx.newPage();
  const errs = [];
  p.on('pageerror', e => { bad++; console.log('[pageerror]', (e.stack || e.message).slice(0, 300)); });
  p.on('console', m => { if (m.type() === 'error') { errs.push(m.text()); console.log('[console]', m.text().slice(0, 160)); } });
  return {p, errs};
}
const until = async (p, f, n, t = 120000) => { const ok = await p.waitForFunction(f, null, {timeout: t, polling: 250}).then(() => true).catch(() => false); console.log(ok ? 'OK  ' : 'MISS', n); if (!ok) bad++; return ok; };

// A: full grass VS rejected, fallback takes over
{
  const {p, errs} = await mkpage({width: 1024, height: 768}, "src.includes('gl_InstanceID/uN') && src.includes('uSoil')");
  await p.goto('http://localhost:8140/index.html');
  await until(p, 'window.__g && __g.ready', 'A boot with broken grass VS');
  const st = await p.evaluate(`(()=>({grassOk:__g.r.P.grass.ok, bad:Object.entries(__g.r.P).filter(([k,v])=>!v.ok).map(([k])=>k), frame:__g.r.frame}))()`);
  console.log('A state', JSON.stringify(st), st.grassOk && st.bad.length === 0 ? 'OK fallback engaged' : 'FAIL A');
  console.log('A logged grass failure:', errs.some(e => e.includes('Shader "grass" failed')) ? 'OK' : 'CHECK');
  await p.close();
}
// B: every grass placement VS rejected, grass skipped but game boots and runs
{
  const {p} = await mkpage({width: 1024, height: 768}, "src.includes('gl_InstanceID/uN')");
  await p.goto('http://localhost:8140/index.html');
  await until(p, 'window.__g && __g.ready && __g.r.frame > 5', 'B boot+render with grass dead');
  const st = await p.evaluate(`(()=>({ready:__g.ready, grassOk:__g.r.P.grass.ok, bad:Object.entries(__g.r.P).filter(([k,v])=>!v.ok).map(([k])=>k), frame:__g.r.frame}))()`);
  console.log('B state', JSON.stringify(st), st.ready && !st.grassOk ? 'OK grass skipped, boot lives' : 'FAIL B');
  await p.close();
}
console.log(bad ? `DONE with ${bad} errors` : 'DONE clean, zero page errors');
await b.close(); s.close();
process.exit(bad ? 1 : 0);
