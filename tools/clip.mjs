// Captures a short gameplay clip as JPEG frames for the README GIF: node tools/clip.mjs
// Mirrors tools/shot.mjs stepping exactly (preamble + fixed loop) so frames match the proven stills.
// Phases: camp (live) -> chase drive along the track (drive/pilot) -> driver view -> photo tracking shot.
// Frames land in $CLIPDIR (default /home/user/scratch/clip_frames); encode with PIL afterwards.
import {launch} from './browser.mjs'; import {serve} from './static.mjs'; import fs from 'fs';
const DIR = process.env.CLIPDIR || '/home/user/scratch/clip_frames';
fs.mkdirSync(DIR, {recursive: true});
const s = await serve([['/', (process.env.SITE || 'dist') + '/']], 8119), b = await launch();
const p = await b.newPage({viewport: {width: 900, height: 560}});
p.on('pageerror', e => console.log('[pageerror]', e.message.slice(0, 300)));
p.on('console', m => { if (m.type() === 'error' && !m.text().includes('favicon')) console.log('[console]', m.text().slice(0, 300)); });
const t0 = Date.now();
await p.goto('http://localhost:8119/index.html?manual&out=1280x800&scale=.5');
const ok = await p.waitForFunction('window.__g && (window.__g.ready || document.querySelector(".err"))', null, {timeout: 120000}).then(() => true).catch(() => false);
const er = await p.evaluate(() => document.querySelector('.err')?.textContent || '').catch(() => '');
console.log('boot', ok, er.slice(0, 200), Date.now() - t0, 'ms');
if (!ok || er) { await b.close(); s.close(); process.exit(1); }

// Phase setups run inside the shot.mjs-style evaluate below. `frames` = fixed steps (1/60s game time each).
const PHASES = [
  ['camp', 90, `g.live = 2; if (typeof g.day.camp === 'function') g.day.camp();`],
  ['drive', 300, `g.cat.jump(6); g.cat.scanned = false; const L = g.r.w.j.track.length, i = g.r.w.trackAt(g.cat.p[0], g.cat.p[2])[0]; g.car.place(((i - 14) % L + L) % L); g.drive = 1; g.cam.set('chase', g.car);`],
  ['driver', 90, `g.drive = 1; g.cam.set('driver', g.car);`],
  ['photo', 90, `g.cat.jump(8); g.cat.scanned = false; const L = g.r.w.j.track.length, i = g.r.w.trackAt(g.cat.p[0], g.cat.p[2])[0]; g.car.place(((i - 3) % L + L) % L); g.mode('photo'); g.cam.zoom = 5; g.hold = 1;
    g.each = () => { g.car.update(1/60, {steer: 0, gas: 0, brake: .8});
      const ex = g.cam.view.p[0], ey = g.cam.view.p[1], ez = g.cam.view.p[2];
      const dx = g.cat.p[0] - ex, dy = (g.cat.p[1] + 1.0) - ey, dz = g.cat.p[2] - ez;
      g.cam.yaw = Math.atan2(dx, -dz); g.cam.pitch = Math.max(-.9, Math.min(.6, Math.atan2(dy, Math.hypot(dx, dz)))); };`],
];
let n = 0;
for (const [mode, fr, js] of PHASES) {
  const t = Date.now();
  const frames = await p.evaluate(async ([js, fr]) => {
    const g = window.__g; g.attract = false; g.r.fade = 1; g.fixed = null; g.each = null; g.hold = 0; g.drive = 0; g.live = 0;
    await (new Function('g', 'return (async () => {' + js + '})()'))(g);
    if (!g.hold) for (let i = 0; i < 150; i++) g.car.update(1 / 60, {steer: 0, gas: 0, brake: 0});
    g.cam.update(1 / 60, g.car, 0, 0, 0, true, 800); g.cam.fresh = true; g.r.reset = 2;
    if (typeof g.fixed === 'function') g.fixed();
    const out = [];
    for (let i = 0; i < fr; i++) {
      g.t += 1 / 60;
      if (g.drive) { const u = g.pilot(); for (let k = 0; k < g.drive; k++) { g.car.update(1 / 60, {steer: u.steer, gas: 1, brake: 0}); g.dust.update(1 / 60, g.car); if (k) g.cam.update(1 / 60, g.car, 0, 0, 0, false, 800); } }
      if (g.each) g.each(i);
      if (g.frozen) g.cat.move = [0, 0, 0]; else g.cat.update(1 / 60, g.frozenCar || g.car, g.cam.view.p);
      if (g.live) for (let k = 0; k < g.live; k++) { g.day.update(1 / 60); if (k) g.crowd.update(1 / 60, g.car, g.carD.W, g.cam.view.p, .8); }
      if (g.live && g.day.phase !== 'drive') g.shot(); else if (!g.fixed) g.cam.update(1 / 60, g.car, 0, 0, 0, true, 800);
      g.draw(); g.cam.fresh = false;
      if (i % 4 === 3) { out.push(document.querySelector('#c').toDataURL('image/jpeg', .85)); await new Promise(r => setTimeout(r)); }
    }
    g.draw();
    return out;
  }, [js, fr]);
  for (const f of frames) { fs.writeFileSync(`${DIR}/f${String(n).padStart(4, '0')}.jpg`, Buffer.from(f.split(',')[1], 'base64')); n++; }
  console.log(mode, frames.length, 'frames', Date.now() - t, 'ms');
}
await b.close(); s.close();
console.log('total frames', n, 'in', DIR);
