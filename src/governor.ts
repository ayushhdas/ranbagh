// Keeps the frame rate steady on whatever device this is: measures the display and the GPU, then trades frames above 30 a second first, render resolution second, detail last.
import type { Renderer, Quality } from './renderer'; import { clamp } from './math';
export const LEVELS: { name: string; q: Quality }[] = [
  { name: 'Highest', q: { grass: 1.25, grassR: 110, lod: 1.25, shafts: true, reflect: true, shells: 10, bloom: true } }, { name: 'High', q: { grass: 1, grassR: 95, lod: 1, shafts: true, reflect: true, shells: 8, bloom: true } }, { name: 'Medium', q: { grass: .7, grassR: 78, lod: .8, shafts: true, reflect: true, shells: 6, bloom: true } }, { name: 'Light', q: { grass: .45, grassR: 60, lod: .62, shafts: true, reflect: false, shells: 4, bloom: true } }];
/** the only resolutions used while playing; all six buffers are made while loading, so changing between them costs nothing */
export const STEPS = [.42, .48, .55, .63, .72, .82, .92, 1];
export class Governor {
  hz = 60; div = 1; level = 1; scale = .63; min = .42; auto = true; private d: number[] = []; private n = 0; private good = 0; private low = 0; private cool = 60; private hist: number[] = []; log: { ms: number; scale: number }[] = []; rec = false; fps = 0; private bad = 0;
  constructor(private r: Renderer) {}
  /** learn the refresh rate from idle animation frames */
  async measure() { const t: number[] = []; await new Promise<void>(ok => { let p = 0; const f = (n: number) => { if (p) t.push(n - p); p = n; if (t.length < 40) requestAnimationFrame(f); else ok(); }; requestAnimationFrame(f); }); t.sort((a, b) => a - b); const m = t[t.length >> 1]; this.hz = [50, 60, 72, 90, 120, 144, 165].reduce((a, b) => Math.abs(b - 1000 / m) < Math.abs(a - 1000 / m) ? b : a); this.div = Math.max(1, Math.round(this.hz / 66)); }
  get target() { return this.hz / this.div; }
  setLevel(l: number) { this.level = clamp(l, 0, 3); this.r.q = { ...LEVELS[this.level].q }; }
  frame(ms: number, w: number, h: number) {
    this.hist.push(ms); if (this.hist.length > 45) this.hist.shift(); this.fps = 1000 / (this.hist.reduce((a, b) => a + b, 0) / this.hist.length); if (this.rec) this.log.push({ ms, scale: this.scale }); this.d.push(ms); this.n++; if (!this.auto || this.n < 30) return; const T = 1000 / this.target; const miss = this.d.filter(x => x > T * 1.35).length / this.d.length; this.d.length = 0; this.n = 0; if (this.cool > 0) { this.cool -= 30; return; } const g = this.r.gpuMs, bud = T * (T > 25 ? .88 : .80); const at = STEPS.reduce((a, b, k) => Math.abs(b - this.scale) < Math.abs(STEPS[a] - this.scale) ? k : a, 0); let k = at;
    /* GPU time grows about as fast as the pixel count for two thirds of the frame */
    if (g > 0) { const up = STEPS[at + 1], r = up ? (up / STEPS[at]) ** 2 : 9; if (g > bud * 1.04 || miss > .3) k--; else if (up && g * (.35 + .65 * r) < bud * .93 && miss < .05) { if (++this.good > this.bad) k++; } else this.good = 0; } else if (miss > .15) k--; else if (++this.good > 4 + this.bad * 4) k++;
    /* a steady 30 with a sharp picture and all the detail is worth more than 60 bought by taking them away: below the normal resolution, give up frames first */
    if (k < at && STEPS[at] <= .64 && this.hz / (this.div + 1) >= 29) { if (++this.low > 1) { this.low = 0; this.div++; this.good = this.bad = 0; this.cool = 60; } return; }
    k = clamp(k, 0, STEPS.length - 1); const s = STEPS[k]; if (k < at) this.bad = Math.min(this.bad + 1, 8); if (k !== at) { this.good = 0; this.scale = s; this.r.resize(w, h, s); this.cool = k < at ? 30 : 60; }
    if (s <= this.min + .01 && (miss > .25 || g > bud * 1.1)) { if (++this.low > 2) { this.low = 0; if (this.level < 3) this.setLevel(this.level + 1); this.cool = 60; } } else this.low = 0; }
}
