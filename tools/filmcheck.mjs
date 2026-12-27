// Turn-5 verification through the real interface: film stocks in the photograph card, then the office wall.
// node tools/filmcheck.mjs
import {launch} from './browser.mjs'; import {serve} from './static.mjs';
const s = await serve([['/', (process.env.SITE || 'dist') + '/']], 8131), b = await launch();
const cx = await b.newContext({viewport: {width: 880, height: 600}});
await cx.addInitScript("{const A=AudioContext;window.AudioContext=class extends A{constructor(o){super({...o,sinkId:{type:'none'}})}}}");
const p = await cx.newPage(); let bad = 0;
p.on('pageerror', e => { bad++; console.log('[pageerror]', (e.stack || e.message).slice(0, 500)); });
const G = f => p.evaluate(f), wait = ms => p.waitForTimeout(ms);
const until = (f, n) => p.waitForFunction(f, null, {timeout: 30000}).catch(() => console.log('NOT REACHED', n));
const click = async q => { await G(`document.querySelector(${JSON.stringify(q)})?.click()`); };
const snap = async path => { await G('__g.want=5'); await p.waitForFunction('__g.want===0', null, {timeout: 60000, polling: 300}).catch(() => {}); await p.screenshot({path, type: 'jpeg', quality: 88, timeout: 90000}); };
await p.goto('http://localhost:8131/index.html');
await until('window.__g && __g.ready', 'boot'); console.log('booted');
await click('.start .go'); await until('!document.querySelector(".campui").classList.contains("hide")', 'camp');
await G(`(()=>{const J=__g.day.jobs;let j=null;for(let i=0;i<200&&!j;i++)j=J.constructor.make('photo',J);J.board=[j]})()`);
await click('.campui .al'); await wait(400); await click('.jb');
await until('__g.day.phase==="drive" && __g.day.jobs.live', 'drive'); console.log('driving');
await G(`(async()=>{const g=__g;g.car.park(120,-90,0);for(let i=0;i<30;i++)g.car.update(1/60,{steer:0,gas:0,brake:0});await g.wild.load(g.car.p,['stag','hind']);const H=(x,z)=>g.r.w.height(x,z);
await g.wild.load(g.car.p,['stag','hind']);
g.mode('photo');g.cam.maxZoom=17;for(let i=0;i<40;i++)g.cam.update(1/60,g.car,0,0,0,true,800);
const st=g.wild.all.find(b=>b.kind==='stag'),hd=g.wild.all.find(b=>b.kind==='hind');
window.__place=()=>{const v=g.cam.view,hl=Math.hypot(v.b[0],v.b[2])||1,dx=v.b[0]/hl,dz=v.b[2]/hl,tx=v.p[0]+dx*13,tz=v.p[2]+dz*13;
st.set=1;st.p=[tx,H(tx,tz),tz];st.last=[...st.p];st.yaw=Math.atan2(v.p[0]-tx,v.p[2]-tz);st.act='alert';st.to=null;
const px=-dz,pz=dx;hd.set=1;hd.p=[tx+px*3.2,H(tx+px*3.2,tz+pz*3.2),tz+pz*3.2];hd.last=[...hd.p];hd.yaw=st.yaw;hd.act='alert';hd.to=null;
g.cam.zoom=g.cam.pz=5;};
window.__place();for(let i=0;i<90;i++)g.wild.update(1/60,g.car,g.cat,g.car.p);window.__place();})()`);
await wait(900);
for (const [f, name] of [[1, 'film-bw'], [2, 'film-night']]) {
  await click(`.film button[data-f="${f}"]`); await wait(250);
  const pressed = await G(`document.querySelector('.film button[data-f="${f}"]').getAttribute('aria-pressed')`);
  console.log('film', f, 'pressed', pressed, 'saved', await G(`localStorage.getItem('rb.film')`));
  await G('window.__place()'); await wait(350); await click('.shut');
  await until('document.querySelector(".card img")', 'photo card ' + name); await wait(700);
  await snap(`/home/user/ranbagh/screenshots/${name}.jpg`);
  if (f === 1) console.log('thumb avg rgb', await G(`(async()=>{const img=new Image();await new Promise(r=>{img.onload=r;img.onerror=r;img.src=__g.day.s.book.chital?.img||''});if(!img.naturalWidth)return 'noimg keys:'+Object.keys(__g.day.s.book).join(',');const c=document.createElement('canvas');c.width=img.width;c.height=img.height;const x=c.getContext('2d');x.drawImage(img,0,0);const d=x.getImageData(0,0,c.width,c.height).data;let R=0,G2=0,B=0,n=0;for(let i=0;i<d.length;i+=40){R+=d[i];G2+=d[i+1];B+=d[i+2];n++}return (n?[Math.round(R/n),Math.round(G2/n),Math.round(B/n)].join('/'):'empty')+' keys:'+Object.keys(__g.day.s.book).join(',')})()`));
  console.log('shot', name);
  await G(`[...document.querySelectorAll('.card .row button')].find(b=>b.textContent.includes('Keep'))?.click()`); await wait(500);
}
await G(`__g.day.finish()`); await until('!document.querySelector(".campui").classList.contains("hide")', 'camp again');
await click('.campui .al'); await wait(900);
await snap('/home/user/ranbagh/screenshots/office-wall.jpg');
console.log('shot office-wall; book:', await G(`Object.keys(__g.day.s.book).join(',')`));
console.log('page errors', bad);
await b.close(); s.close();
