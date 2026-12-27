// On-device self check: runs automated tests inside the running game on the player's own
// hardware and produces a plain-text report that can be downloaded/copied and sent back
// for per-device diagnosis. No report ever leaves the device unless the player sends it.
const errs: string[] = [];
(window as unknown as { __rbErrs: string[] }).__rbErrs = errs;
addEventListener('error', e => { if (errs.length < 30) errs.push(`error: ${e.message} @ ${(e.filename || '').split('/').pop()}:${e.lineno}`); });
addEventListener('unhandledrejection', e => { if (errs.length < 30) errs.push('reject: ' + String(((e as PromiseRejectionEvent).reason as { stack?: string })?.stack || (e as PromiseRejectionEvent).reason).slice(0, 180)); });

const BUILD = 'gentle-drive car v2';
const wait = (ms: number) => new Promise(r => setTimeout(r, ms));
async function until(fn: () => boolean, ms: number) { const t0 = performance.now(); while (performance.now() - t0 < ms) { if (fn()) return true; await wait(150); } return fn(); }
const wrap = (a: number) => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };

export class SelfTest {
  active = false;
  private running = false;
  private mode = '';
  private t = 0;
  private done: (() => void) | null = null;
  private samples: { t: number; w: number; kmh: number; gear: number }[] = [];
  private w0 = 0;
  private dropped = false;
  private brakeStart: { t: number; d: number; kmh: number } | null = null;
  private brakeStop = -1;
  private brakeDist = -1;
  private revMax = 0;
  private revT5 = -1;
  private h0: number | null = null;
  private steerR = 0;
  private steerL = 0;

  constructor(private g: any) {}

  private ret(o: { steer: number; gas: number; brake: number }) {
    const i = this.g.inp;
    i.gas = o.gas; i.brake = o.brake; i.steer = o.steer;
    return o;
  }

  /** Called by the game loop every step while the check drives the jeep itself. */
  drive(dt: number) {
    const car = this.g.car;
    this.t += dt;
    if (this.mode === 'accel') {
      const kmh = car.speed * 3.6;
      const prev = this.samples[this.samples.length - 1];
      if (prev && prev.kmh > 15 && kmh < prev.kmh * .45) this.dropped = true;
      this.samples.push({ t: this.t, w: (performance.now() - this.w0) / 1000, kmh, gear: car.gear });
      if (this.t >= 12 || (this.dropped && this.t > 4)) this.finish();
      return this.ret({ steer: 0, gas: 1, brake: 0 });
    }
    if (this.mode === 'brake') {
      const bs = (this.brakeStart ??= { t: this.t, d: car.dist, kmh: car.speed * 3.6 });
      if ((Math.abs(car.speed) < .5 && this.t > .8) || this.t >= 10) {
        this.brakeStop = +(this.t - bs.t).toFixed(2);
        this.brakeDist = +Math.abs(car.dist - bs.d).toFixed(1);
        this.finish();
      }
      return this.ret({ steer: 0, gas: 0, brake: 1 });
    }
    if (this.mode === 'reverse') {
      const k = Math.abs(car.speed * 3.6);
      if (k > this.revMax) this.revMax = k;
      if (this.revT5 < 0 && car.speed <= -1.39) this.revT5 = +this.t.toFixed(2);
      if (this.t >= 4) this.finish();
      return this.ret({ steer: 0, gas: 0, brake: 1 });
    }
    if (this.mode === 'roll') {
      if (this.t >= 2.5) this.finish();
      return this.ret({ steer: 0, gas: .6, brake: 0 });
    }
    if (this.mode === 'steerR' || this.mode === 'steerL') {
      const h0 = (this.h0 ??= car.heading);
      if (this.t >= 2.5) {
        const d = +(wrap(car.heading - h0) * 180 / Math.PI).toFixed(1);
        if (this.mode === 'steerR') this.steerR = d; else this.steerL = d;
        this.finish();
      }
      return this.ret({ steer: this.mode === 'steerR' ? 1 : -1, gas: .8, brake: 0 });
    }
    return this.ret({ steer: 0, gas: 0, brake: 0 });
  }

  private finish() { this.mode = ''; const d = this.done; this.done = null; if (d) d(); }
  private phase(name: string) {
    this.mode = name; this.t = 0;
    if (name === 'accel') { this.samples = []; this.w0 = performance.now(); this.dropped = false; }
    if (name === 'brake') this.brakeStart = null;
    if (name === 'reverse') { this.revMax = 0; this.revT5 = -1; }
    if (name === 'steerR' || name === 'steerL') this.h0 = null;
    return new Promise<void>(res => { this.done = res; });
  }

  async run() {
    const g = this.g;
    if (this.active || this.running) return;
    this.running = true;
    try { g.close(); } catch { /* no card open */ }
    const lines: string[] = [];
    const L = (s = '') => {
      lines.push(s);
      const el = document.querySelector('.stlog') as HTMLElement | null;
      if (el) { el.textContent = lines.join('\n'); el.scrollTop = el.scrollHeight; }
    };
    g.card('Device check', '<p>Running automated checks on this device. The jeep will drive itself for a short while — keep this tab open.</p><pre class="stlog"></pre>', [['Close', () => g.close()]]);
    let pass = 0, fail = 0;
    const chk = (name: string, ok: boolean, detail: string) => { L(`${ok ? 'PASS' : 'FAIL'} ${name} — ${detail}`); if (ok) pass++; else fail++; };
    const guard = async (name: string, fn: () => void | Promise<void>) => { try { await fn(); } catch (e) { fail++; L(`FAIL ${name} — threw ${String((e as Error)?.stack || e).slice(0, 180)}`); } };
    try {
      L('RANBagh — on-device self check report');
      L(`date: ${new Date().toISOString()}`);
      L(`build: ${BUILD}`);
      L(`page: ${location.origin}${location.pathname}`);
      L('');
      L('== DEVICE ==');
      await guard('device info', () => {
        const cv = document.querySelector('#c') as HTMLCanvasElement | null;
        let gpu = 'n/a';
        try {
          const gl = (cv?.getContext('webgl2') || null) as unknown as WebGL2RenderingContext | null;
          const ext = gl?.getExtension('WEBGL_debug_renderer_info') as { UNMASKED_RENDERER_WEBGL: number } | null;
          if (gl && ext) gpu = String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL));
          else if (gl) gpu = String(gl.getParameter(gl.RENDERER));
        } catch { /* keep n/a */ }
        L(`userAgent: ${navigator.userAgent}`);
        L(`platform: ${navigator.platform} cores: ${navigator.hardwareConcurrency ?? 'n/a'} deviceMemory: ${(navigator as unknown as { deviceMemory?: string }).deviceMemory ?? 'n/a'}`);
        L(`viewport: ${innerWidth}x${innerHeight} dpr: ${devicePixelRatio} screen: ${screen.width}x${screen.height}`);
        L(`touchPoints: ${navigator.maxTouchPoints} coarsePointer: ${matchMedia('(pointer:coarse)').matches} orientation: ${screen.orientation?.type ?? 'n/a'}`);
        L(`webgl2: ${!!window.WebGL2RenderingContext} gpu: ${gpu}`);
        L(`canvasPixels: ${cv?.width ?? '?'}x${cv?.height ?? '?'}`);
        L(`governor: scale=${g.gov?.scale} div=${g.gov?.div} auto=${g.gov?.auto} level=${g.gov?.level ?? 'n/a'}`);
      });
      L('');
      L('== ERRORS CAPTURED IN GAME ==');
      L(errs.length ? errs.join('\n') : 'none');
      L('');
      L('== PERFORMANCE (idle, 1.5s) ==');
      await guard('fps sample', async () => {
        const ds: number[] = [];
        await new Promise<void>(res => {
          let last = performance.now(); const t0 = last;
          const f = (n: number) => { ds.push(n - last); last = n; if (n - t0 < 1500) requestAnimationFrame(f); else res(); };
          requestAnimationFrame(f);
        });
        const mean = ds.reduce((a, b) => a + b, 0) / Math.max(1, ds.length);
        L(`frames: ${ds.length} avgFps: ${(1000 / mean).toFixed(1)} worstFrameMs: ${Math.max(...ds, 0).toFixed(0)}`);
      });
      L('');
      L('== STORAGE / SAVE ==');
      await guard('storage', async () => {
        let ok = false;
        try { localStorage.setItem('rb.selftest', '1'); ok = localStorage.getItem('rb.selftest') === '1'; localStorage.removeItem('rb.selftest'); } catch { ok = false; }
        let save = 'n/a';
        try { const s = JSON.parse(localStorage.getItem('rb.save') ?? 'null'); if (s) save = `day ${s.day} money ${s.money} rep ${s.rep} stars ${s.stars?.length}`; } catch { save = 'unparseable'; }
        let disp = 'n/a';
        try { disp = localStorage.getItem('rb.display') ?? 'default'; } catch { /* ignore */ }
        chk('localStorage', ok, `write/read ${ok ? 'ok' : 'BROKEN'}; save: ${save}; display: ${disp}`);
      });
      L('');
      L('== STARTING SOLO DRIVE FOR TESTS ==');
      await guard('enter drive', async () => {
        for (let k = 0; k < 6 && g.day.phase !== 'drive'; k++) {
          const p = g.day.alone(null);
          await until(() => !g.day.busy, 60000);
          await p;
        }
        const ok = await until(() => g.day.phase === 'drive' && !g.day.busy, 120000);
        L(`phase: ${g.day.phase} busy: ${g.day.busy} party: ${g.day.party?.id ?? 'none'} (${ok ? 'ok' : 'TIMEOUT'})`);
      });
      L('');
      L('== INPUT ==');
      await guard('keyboard input', async () => {
        dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', bubbles: true }));
        await until(() => g.inp.gas > .5, 8000);
        const held = g.inp.gas;
        dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW', bubbles: true }));
        await until(() => g.inp.gas === 0, 8000);
        const rel = g.inp.gas;
        chk('keyboard W', held > .5 && rel === 0, `gas while held: ${held}, after release: ${rel}`);
      });
      await guard('touch pedals', async () => {
        const el = document.querySelector('.ped.gas') as HTMLElement | null;
        if (!el) { chk('touch pedals', false, 'gas pedal element not found'); return; }
        const r = el.getBoundingClientRect();
        const x = r.left + r.width / 2, y = r.top + r.height * .4;
        el.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 991, bubbles: true, clientX: x, clientY: y, pointerType: 'touch' }));
        await until(() => g.inp.gas > .2, 8000);
        const held = g.inp.gas;
        el.dispatchEvent(new PointerEvent('pointerup', { pointerId: 991, bubbles: true, clientX: x, clientY: y, pointerType: 'touch' }));
        await until(() => g.inp.gas === 0, 8000);
        const rel = g.inp.gas;
        chk('touch Go pedal', held > .2 && rel === 0, `gas while held: ${held?.toFixed(2)}, after release: ${rel}`);
      });
      await guard('control layout', () => {
        const q = (s: string) => { const e = document.querySelector(s) as HTMLElement | null; if (!e) return null; const r = e.getBoundingClientRect(); return { r: Math.round(r.right), w: Math.round(r.width) }; };
        const steer = q('.steer'), gasP = q('.ped.gas'), brk = q('.ped.brk');
        const over = Math.max(0, ...( [steer, gasP, brk].map(v => (v ? v.r : 0) - innerWidth) ));
        L(`steer right: ${steer?.r} gas right: ${gasP?.r} brake right: ${brk?.r} viewportW: ${innerWidth}`);
        chk('controls inside viewport', over <= 0, over <= 0 ? 'all controls within screen width' : `overflow by ${over}px`);
      });
      L('');
      L('== CAMERAS / TOGGLES ==');
      await guard('camera modes', async () => {
        const seen: string[] = [];
        for (const m of ['driver', 'chase', 'photo', 'leave']) { g.mode(m); await wait(250); seen.push(`${m}->${g.cam.mode}`); }
        g.mode('chase');
        const ok = seen[0] === 'driver->driver' && seen[1] === 'chase->chase' && seen[2] === 'photo->photo';
        chk('camera cycle', ok, seen.join(' '));
      });
      await guard('lights toggle', async () => {
        const b = document.querySelector('.hud .lig') as HTMLButtonElement | null;
        const a = b?.getAttribute('aria-pressed');
        g.toggleLights(); await wait(150);
        const mid = b?.getAttribute('aria-pressed');
        g.toggleLights(); await wait(150);
        const end = b?.getAttribute('aria-pressed');
        chk('lights', a !== mid && end === a, `${a} -> ${mid} -> ${end}`);
      });
      await guard('binoculars toggle', async () => {
        g.toggleBino(); await wait(200);
        const on = document.body.classList.contains('bino-on');
        g.toggleBino(); await wait(200);
        const off = document.body.classList.contains('bino-on');
        chk('binoculars', on && !off, `on: ${on} off: ${!off}`);
      });
      await guard('horn', () => { g.horn(); chk('horn call', true, 'called without throwing'); });
      await guard('audio', () => {
        const ctx = (g.snd as { ctx?: AudioContext })?.ctx;
        L(`audioContext: ${ctx ? `${ctx.state} sampleRate ${ctx.sampleRate}` : 'n/a (not created yet)'}`);
      });
      L('');
      L('== ACCELERATION: FIXED-STEP (physics only, 60Hz steps) ==');
      let fixedT25 = -1;
      await guard('fixed-step accel', () => {
        const car = g.car, cp = g.r.w.j.camp.park;
        car.park(cp[0], cp[1], cp[2]);
        let vmax = 0; const hits: Record<string, number> = {}; const prof: Record<string, number> = {};
        for (let i = 0; i < 1800; i++) {
          car.update(1 / 60, { steer: 0, gas: 1, brake: 0 });
          const t = (i + 1) / 60, k = car.speed * 3.6;
          if (k > vmax) vmax = k;
          if (hits.t10 === undefined && car.speed >= 2.78) hits.t10 = +t.toFixed(2);
          if (hits.t25 === undefined && car.speed >= 6.94) hits.t25 = +t.toFixed(2);
          if (hits.t50 === undefined && car.speed >= 13.89) hits.t50 = +t.toFixed(2);
          if (i === 59) prof['1s'] = +k.toFixed(1);
          if (i === 119) prof['2s'] = +k.toFixed(1);
          if (i === 179) prof['3s'] = +k.toFixed(1);
          if (i === 299) prof['5s'] = +k.toFixed(1);
        }
        fixedT25 = hits.t25 ?? -1;
        L(`profile km/h: ${JSON.stringify(prof)}`);
        L(`t10: ${hits.t10 ?? '>30s'}s t25: ${hits.t25 ?? '>30s'}s t50: ${hits.t50 ?? '>30s'}s vmax30s: ${vmax.toFixed(1)} km/h`);
      });
      L('');
      L('== ACCELERATION: REAL GAME LOOP (as the player feels it) ==');
      let realT25 = -1, realEnd = 0;
      await guard('real-loop accel', async () => {
        const car = g.car, cp = g.r.w.j.camp.park;
        car.park(cp[0], cp[1], cp[2]);
        g.cam.set('chase', car);
        this.active = true;
        await this.phase('accel');
        const S = this.samples;
        const hit = (v: number) => { const s = S.find(x => x.kmh >= v); return s ? { g: +s.t.toFixed(2), w: +s.w.toFixed(2) } : null; };
        const h10 = hit(10), h25 = hit(25), h50 = hit(50);
        realT25 = h25 ? h25.g : -1;
        realEnd = S.length ? S[S.length - 1].kmh : 0;
        const at = (sec: number) => { const s = S.find(x => x.t >= sec); return s ? +s.kmh.toFixed(1) : null; };
        const vmax = Math.max(0, ...S.map(x => x.kmh));
        L(`profile km/h at game-time 1s/2s/3s/5s/8s: ${at(1)} / ${at(2)} / ${at(3)} / ${at(5)} / ${at(8)}`);
        L(`t10: ${h10 ? h10.g + 's game (' + h10.w + 's wall)' : '>12s'}  t25: ${h25 ? h25.g + 's game (' + h25.w + 's wall)' : '>12s'}  t50: ${h50 ? h50.g + 's game (' + h50.w + 's wall)' : '>12s'}`);
        const wallSpan = S.length ? S[S.length - 1].w : 0;
        L(`vmax: ${vmax.toFixed(1)} km/h endSpeed: ${realEnd.toFixed(1)} km/h samples: ${S.length} over ${wallSpan.toFixed(1)}s wall (${wallSpan > 0 ? Math.round(S.length / wallSpan) : '?'} steps/s, game/wall ${(S.length ? S[S.length - 1].t / Math.max(wallSpan, .001) : 0).toFixed(2)})${this.dropped ? ' NOTE: speed crashed mid-test (hit something) — later samples after the hit are invalid' : ''}`);
        if (fixedT25 > 0 && realT25 > 0) {
          const ratio = realT25 / fixedT25;
          chk('real-loop vs fixed-step t25', ratio >= .7 && ratio <= 1.4, `ratio ${ratio.toFixed(2)} (real ${realT25}s / fixed ${fixedT25}s) — ~0.5 means car physics runs twice per frame; >1.4 means low fps is stretching game time`);
        } else {
          L('real-vs-fixed ratio: not computable (a threshold was not reached)');
        }
      });
      L('');
      L('== BRAKE / REVERSE / STEERING (real loop) ==');
      await guard('brake test', async () => {
        if (realEnd < 22) { L(`brake: SKIPPED (only ${realEnd.toFixed(0)} km/h at end of accel test)`); return; }
        this.brakeStop = -1;
        await this.phase('brake');
        chk('brake from ~50', this.brakeStop > 0 && this.brakeStop < 8, `stop in ${this.brakeStop}s over ${this.brakeDist} m`);
      });
      await guard('reverse test', async () => {
        const car = g.car;
        if (Math.abs(car.speed) > 1) { this.active = true; await this.phase('brake'); }
        await this.phase('reverse');
        L(`reverse: 0 to -5 km/h in ${this.revT5 < 0 ? '>4s' : this.revT5 + 's'}, vmax ${this.revMax.toFixed(1)} km/h`);
      });
      await guard('steering test', async () => {
        this.steerR = 0; this.steerL = 0;
        const steerOnce = async (dir: string) => {
          const cp = g.r.w.j.camp.park;
          g.car.park(cp[0], cp[1], cp[2]); g.cam.set('chase', g.car); await wait(300);
          await this.phase('roll');
          await this.phase(dir);
          return dir === 'steerR' ? this.steerR : this.steerL;
        };
        this.steerR = await steerOnce('steerR');
        this.steerL = await steerOnce('steerL');
        const ok = Math.abs(this.steerR) > 4 && Math.abs(this.steerL) > 4 && Math.sign(this.steerR) !== Math.sign(this.steerL);
        chk('steering directions', ok, `right input heading change ${this.steerR}deg, left input ${this.steerL}deg (signs must oppose)`);
      });
      this.active = false;
      try { g.mode('chase'); } catch { /* ignore */ }
      L('');
      L('== ERRORS CAPTURED DURING CHECK ==');
      L(errs.length ? errs.join('\n') : 'none');
      L('');
      L(`SUMMARY: ${pass} PASS, ${fail} FAIL`);
      L('End of report — please send this whole text back.');
    } catch (e) {
      this.active = false;
      L('');
      L('SELF-TEST ABORTED: ' + String((e as Error)?.stack || e).slice(0, 300));
    }
    this.running = false;
    const report = lines.join('\n');
    g.card('Device check report', '<pre class="strep"></pre><p>Save this report and send it back — everything above was measured on this exact device.</p>', [
      ['Download report', () => {
        try {
          const a = document.createElement('a');
          a.href = URL.createObjectURL(new Blob([report], { type: 'text/plain' }));
          a.download = 'ranbagh-device-report.txt';
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 4000);
        } catch { /* download unsupported */ }
      }],
      ['Copy report', (b: HTMLButtonElement) => {
        const done = () => { b.textContent = 'Copied ✓'; };
        if (navigator.clipboard?.writeText) navigator.clipboard.writeText(report).then(done, () => { b.textContent = 'Copy failed — use Download'; });
        else b.textContent = 'Copy unavailable — use Download';
      }],
      ['Close', () => g.close()],
    ]);
    const pre = document.querySelector('.strep');
    if (pre) pre.textContent = report;
  }
}
