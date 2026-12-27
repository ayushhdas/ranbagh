// Sound: real recordings, cut and cleaned by tools/sound/build.py, and spoken lines cut by tools/sound/voice.py.
// Loops (engine, tyres, wind, forest) run all the time and only change loudness and speed; everything else is played once.
import { clamp, lerp, smooth, type V3 } from './math'; import { FX } from './sounds'; import { VOICE } from './voices';
export interface Drive {
  rpm: number; load: number; speed: number; rough: number; slip: number; brush: number; bump: number; hit: number; forest: number; inside: boolean; /** false in camp */ running: boolean;
  /** what is under the wheels, each 0 to 1 */ gravel: number; grass: number; mud: number; splash: number; clunk: number; gust: number; /** flowing water close by, 0 to 1 */ brook: number;
}
interface Loop { s: AudioBufferSourceNode; g: GainNode }
interface Play { gain?: number; rate?: number; at?: number; vary?: number }
/** engine recordings by speed: under load, and rolling with the foot off */
const LOAD: [string, number][] = [['e900', 900], ['e1500', 1500], ['e2500', 2490], ['e3400', 3360], ['e4650', 4650]], COAST: [string, number][] = [['e900', 900], ['c1500', 1500], ['c2700', 2700]];
/** birds of the forest, of open ground and of the water's edge: name, loudness, cries in a row */
const BIRDS: Record<'wood' | 'open' | 'water', [string, number, number][]> = { wood: [['koel', .8, 1], ['barbet', .8, 2], ['hornbill', .6, 3], ['junglefowl', .7, 2], ['hawk', .8, 3]], open: [['francolin', .7, 2], ['hawk', .8, 4], ['lapwing', .6, 1], ['koel', .6, 1]], water: [['lapwing', .8, 2], ['francolin', .5, 1], ['barbet', .6, 1]] };
const rnd = Math.random, EDGE = .06;

export class Sound {
  c: BaseAudioContext | null = null; vol = .8; /** the people talking, and the soundtrack, each silenced on their own */ voOn = true; musOn = true; /** loudness of the jeep's engine: the quiet exhaust lowers it */ engine = 1;
  /** set before each call of an animal: forest in between, 0 to 1, and its true direction when it is close and large */ place: { wood: number; at: V3 | null } = { wood: 0, at: null };
  /** how many voices were placed in true 3D so far, and what was played (tests) */ heroes = 0; log: string[] = [];
  /** kept here on purpose: a browser may drop a decoder nobody holds, and then it never answers */ decoder: OfflineAudioContext | null = null; private words: Promise<ArrayBuffer | null> | null = null; private B: Record<string, AudioBuffer> = {}; private left: Record<string, number> = {};
  private master!: GainNode; private fx!: GainNode; private vo!: GainNode; private eng!: BiquadFilterNode; private ground!: BiquadFilterNode; private far!: ConvolverNode; private L: Record<string, Loop> = {};
  private heroT = 0; private clunkT = 0; private splashT = 0; private bumpT = 0; private hitT = 0; private birdT = 2; private wade = 0; private jolt = 0; private rocking = .4; private motorOn = 0; private started = false; private spoke = 0; private live = 0; private hunt = 0; private speaking: AudioBufferSourceNode[] = []; private bikeLoop: { s: AudioBufferSourceNode; g: GainNode; f: BiquadFilterNode; p: StereoPannerNode } | null = null;
  private musG!: GainNode; private musD!: GainNode; private musNow: { s: AudioBufferSourceNode; g: GainNode; t: string | null } | null = null;
  private musWant: string | null = null; private musBuf: Record<string, AudioBuffer> = {}; private musFetch: ((url: string) => Promise<ArrayBuffer>) | null = null; private musLoading: string | null = null;

  /** unpacks all recordings while the game loads, so that nothing has to be decoded while driving */
  async prepare(fetchBuf: (url: string) => Promise<ArrayBuffer>) {
    this.musFetch = fetchBuf;
    const P = await fetchBuf('./s/fx.snd'), d = this.decoder = new OfflineAudioContext(1, 1, 44100);
    const all = Promise.all(Object.entries(FX).map(async ([n, [o, l]]) => { this.B[n] = await d.decodeAudioData(P.slice(o, o + l)); })).then(() => { this.decoder = null; this.setup(); });
    await Promise.race([all, new Promise(r => setTimeout(r, 8000))]); // the game never waits long for its sound; it joins in when it is ready
  }
  /** the spoken lines, fetched after the start */
  voices(fetchBuf: (url: string) => Promise<ArrayBuffer>) { this.words ??= fetchBuf('./s/voice.snd').catch(() => null); }
  /** needs a tap or a click first; `into` is for tests that render to memory */
  start(into?: BaseAudioContext) { if (this.c) { if (this.c instanceof AudioContext) void this.c.resume(); return; } const c = this.c = into ?? new AudioContext({ latencyHint: /* larger blocks: a busy tablet crackles with the smallest ones */ 'balanced' });
    const gain = (v: number, to: AudioNode) => { const g = c.createGain(); g.gain.value = v; g.connect(to); return g; }, low = (f: number, to: AudioNode) => { const b = c.createBiquadFilter(); b.type = 'lowpass'; b.frequency.value = f; b.Q.value = .5; b.connect(to); return b; };
    const k = c.createDynamicsCompressor(); k.threshold.value = -9; k.knee.value = 8; k.ratio.value = 5; k.attack.value = .004; k.release.value = .18; k.connect(c.destination); this.master = gain(0, k); this.master.gain.setTargetAtTime(this.vol, c.currentTime, .5); this.fx = gain(1, this.master); this.vo = gain(1.3, this.master); this.musG = gain(1, this.master); this.musD = gain(1, this.musG); this.eng = low(5000, this.fx); this.ground = low(9000, this.fx);
    // the open forest answering a far call: a soft, dull tail
    const n = Math.round(c.sampleRate * 1.5), ir = c.createBuffer(2, n, c.sampleRate); for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); let a = 0, b = 0; for (let i = 0; i < n; i++) { const t = i / c.sampleRate; a += ((rnd() * 2 - 1) - a) * lerp(.35, .07, Math.min(1, t)); b += (a - b) * .5; d[i] = b * Math.min(1, t / .03) * Math.exp(-t * 4.2); } } this.far = c.createConvolver(); this.far.buffer = ir; this.far.connect(gain(.9, this.fx));
    this.setup();
    if (this.musWant) { const t = this.musWant; this.musWant = null; this.music(t); }
  }
  /** loops start once both the sound card and the recordings are there */
  private setup() { const c = this.c; if (!c || Object.keys(this.B).length < Object.keys(FX).length || this.L.e900) return; for (const n of [...new Set([...LOAD, ...COAST].map(q => q[0]))]) this.loop(n, this.eng); for (const n of ['gravel', 'earth', 'stems', 'mud', 'skid', 'brush', 'wade', 'rattle']) this.loop(n, this.ground); for (const n of ['wind', 'leaf', 'forest', 'brook']) this.loop(n, this.fx); }
  private source(n: string) { const s = this.c!.createBufferSource(), l = FX[n][2]; s.buffer = this.B[n]; if (l) { s.loop = true; s.loopStart = EDGE; s.loopEnd = EDGE + l; } return s; }
  private loop(n: string, to: AudioNode) { const s = this.source(n), g = this.c!.createGain(); g.gain.value = 0; s.connect(g); g.connect(to); s.start(0, EDGE + rnd() * (FX[n][2]! - .1)); this.L[n] = { s, g }; }
  /** glides to a value; leaves the sound thread alone when nothing audible changes */
  private last = new Map<AudioParam, number>();
  private set(p: AudioParam, v: number, k = .06) { const o = this.last.get(p); if (o !== undefined && Math.abs(v - o) <= Math.max(.0008, Math.abs(o) * .006)) return; this.last.set(p, v); p.setTargetAtTime(v, this.c!.currentTime, k); }
  get on() { return !!this.c && (this.c.state === 'running' || !(this.c instanceof AudioContext)) && !!this.L.e900; }

  update(dt: number, s: Drive) {
    if (!this.on) return; const c = this.c!, T = c.currentTime, L = this.L, G = (n: string, g: number, rate = 1, k = .08) => { this.set(L[n].g.gain, g, k); this.set(L[n].s.playbackRate, rate, k); };
    // the jeep: neighbouring recordings faded into each other by engine speed, and between pulling and rolling
    if (s.running && !this.started) { this.started = true; this.motorOn = 0; this.once('starter', this.eng, { gain: .55 * this.engine, vary: 0 }); this.hunt = -1.5; } else if (!s.running) this.started = false;
    this.hunt += dt; this.motorOn = clamp(this.motorOn + (s.running && this.hunt > 0 ? dt / .5 : -dt / .35)); const idle = smooth(1300, 800, s.rpm), r = clamp(s.rpm * (1 + idle * .012 * (Math.sin(T * 1.7) + Math.sin(T * 4.3 + 1))), 650, 5200), pull = smooth(.05, .75, s.load), W: Record<string, number> = {}, R: Record<string, number> = {};
    for (const [set, w] of [[LOAD, Math.sqrt(pull)], [COAST, Math.sqrt(1 - pull)]] as [typeof LOAD, number][]) { let i = 0; while (i < set.length - 2 && r > set[i + 1][1]) i++; const u = clamp(Math.log(r / set[i][1]) / Math.log(set[i + 1][1] / set[i][1])); for (const [j, a] of [[i, Math.cos(u * Math.PI / 2)], [i + 1, Math.sin(u * Math.PI / 2)]]) { const [n, base] = set[j]; W[n] = Math.hypot(W[n] ?? 0, a * w); R[n] = r / base; } }
    const loud = lerp(.17, .50, smooth(700, 4300, r)) * lerp(.62, 1, pull) * this.engine * this.motorOn; for (const n of ['e900', 'e1500', 'e2500', 'e3400', 'e4650', 'c1500', 'c2700']) { this.set(L[n].g.gain, (W[n] ?? 0) * loud, .05); if (R[n]) this.set(L[n].s.playbackRate, R[n], .035); } this.set(this.eng.frequency, lerp(1500, 5200, pull) * lerp(.75, 1.3, smooth(700, 4000, r)) * (s.inside ? .8 : 1), .09);
    // tyres
    const v = Math.abs(s.speed), roll = smooth(.2, 10, v), spin = clamp(s.slip * .10 - .05, 0, .55), pace = lerp(.82, 1.16, smooth(1, 18, v)); /* the springs move all the time: only what stands out from the usual rocking is a bump */ const over = s.bump - this.rocking * 1.15 - .5; this.rocking += (Math.min(s.bump, 2.5) - this.rocking) * Math.min(1, dt * 1.6); this.wade = Math.max(this.wade * Math.exp(-dt * 2.2), s.splash); this.jolt = Math.max(this.jolt * Math.exp(-dt * 5), s.clunk, clamp(over * .6)); this.set(this.ground.frequency, lerp(2600, 11000, smooth(0, 9, v)) * (s.inside ? .75 : 1), .1);
    G('gravel', s.gravel * (roll * .42 + spin * .5), pace); G('earth', roll * (.30 + .24 * s.gravel + .22 * clamp(this.rocking)), pace); G('stems', s.grass * (roll * .50 + spin * .35), pace); G('mud', s.mud * (roll * .62 + spin * .8), pace); G('skid', spin * (1 - s.mud * .6) * smooth(.5, 4, v), lerp(.9, 1.1, spin)); G('brush', clamp(s.brush) * .42, pace); G('wade', clamp(this.wade) * .55 * smooth(.2, 2.5, v), pace); G('rattle', clamp(roll * (.02 + .09 * clamp(this.rocking)) + this.jolt * .22) * smooth(.3, 2, v), 1);
    // the air
    G('wind', .045 + s.gust * .13 + smooth(4, 22, v) * .40, lerp(.94, 1.12, smooth(0, 20, v)), .3); G('leaf', (.02 + s.gust * .26) * (.45 + .55 * s.forest), 1, .35); G('forest', (.20 + .22 * s.forest) * (1 + .3 * Math.sin(T * .09)), 1, .6); G('brook', s.brook * .30, 1, .4);
    // knocks
    this.clunkT -= dt; this.splashT -= dt; this.bumpT -= dt; this.hitT -= dt; if (s.clunk > .1 && this.clunkT < 0) { this.clunkT = .42; this.any('knock', this.fx, { gain: .16 + .44 * s.clunk, vary: .1 }); } else if (over > 0 && this.bumpT < 0 && this.clunkT < .1) { this.bumpT = .45; this.any('bump', this.fx, { gain: Math.min(.14 + over * .2, .55), vary: .12 }); }
    if (s.splash > .1 && this.splashT < 0) { this.splashT = .34 + rnd() * .22; this.any('splash', this.fx, { gain: .2 + .5 * s.splash, vary: .1 }); } if (s.hit > .8 && this.hitT < 0) { this.hitT = .6; this.any('crash', this.fx, { gain: Math.min(.3 + s.hit * .09, .95), vary: .06 }); }
    this.birdT -= dt; if (this.birdT < 0) { this.birdT = 3.5 + rnd() * 9; const k = s.brook > .25 && rnd() < .5 ? 'water' : rnd() < s.forest ? 'wood' : 'open', Q = BIRDS[k], [n, g, m] = Q[rnd() * Q.length | 0]; this.place = { wood: .15 + rnd() * .4, at: null }; const out = this.spot(rnd() * 1.7 - .85, 40 + rnd() * rnd() * 170, g * 1.5, 1, .55); let t = 0; for (let i = 0, N = 1 + (rnd() * m | 0), rate = .96 + rnd() * .08; i < N; i++) { const b = this.any(n, out, { at: t, rate, vary: .01 }); t += b + .5 + rnd() * 1.2; } }
    // everything steps back a little while somebody speaks
    this.set(this.fx.gain, T < this.spoke ? .38 : 1, T < this.spoke ? .10 : .45);
    this.set(this.musD.gain, T < this.spoke ? .3 : 1, .3);
  }

  /** one recording, once. Gives back how long it lasts */
  /** one footstep on the named ground: a short slice of a ground loop, struck and damped */
  step(ground: string, vol = .5) { if (!this.on || !this.B[ground]) return; const c = this.c!, s = this.source(ground), g = c.createGain(), t = c.currentTime; s.loop = false; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol * (.8 + rnd() * .4), t + .012); g.gain.exponentialRampToValueAtTime(.001, t + .2); s.playbackRate.value = .85 + rnd() * .3; s.connect(g); g.connect(this.fx); s.start(t, EDGE + rnd() * 2.5); s.stop(t + .24); }
  private once(n: string, to: AudioNode, o: Play = {}) { const c = this.c!, b = this.B[n]; if (!b) this.log.push('MISSING ' + n); if (!b || this.live > 26) return 0; const s = this.source(n), g = c.createGain(), v = o.vary ?? .05, r = (o.rate ?? 1) * (1 + (rnd() * 2 - 1) * v); s.playbackRate.value = r; g.gain.value = (o.gain ?? 1) * (1 - rnd() * v * 2); s.connect(g); g.connect(to); this.live++; s.onended = () => { this.live--; g.disconnect(); }; s.start(c.currentTime + .005 + (o.at ?? 0)); if (this.log.push(n) > 60) this.log.shift(); return b.duration / r; }
  /** one of several recordings of the same thing, never the same twice in a row */
  private any(n: string, to: AudioNode, o: Play = {}) { if (this.B[n]) return this.once(n, to, o); let k = 0; while (this.B[n + k]) k++; if (!k) return this.once(n, to, o); let i = rnd() * k | 0; if (k > 1 && i === this.left[n]) i = (i + 1) % k; this.left[n] = i; return this.once(n + i, to, o); }
  /** a place in the world for a call: quieter and duller with distance, duller still behind trees, with the forest answering */
  private spot(pan: number, d: number, vol: number, dull = 1, echo = .3): AudioNode { if (!isFinite(pan)) pan = 0; if (!isFinite(d) || d < 0) d = 1; if (!isFinite(vol)) vol = 0; if (!isFinite(dull)) dull = 1; if (!isFinite(echo)) echo = .3; const c = this.c!, lp = c.createBiquadFilter(), g = c.createGain(), P = this.place, w = clamp(isFinite(P.wood) ? P.wood : 0); this.place = { wood: 0, at: null }; lp.type = 'lowpass'; lp.Q.value = .4; lp.frequency.value = Math.max(420, lerp(11000, 1700, smooth(15, 380, d)) * dull * Math.pow(.17, w)); g.gain.value = 1.35 * vol / (1 + d / 55) * (1 - .4 * w); g.connect(lp); let p: AudioNode;
    if (P.at && isFinite(P.at[0]) && isFinite(P.at[1]) && isFinite(P.at[2]) && c.currentTime > this.heroT) { /* one true-direction voice at a time: it costs more than all the others together */ this.heroT = c.currentTime + 1.6; const h = c.createPanner(), l = Math.hypot(...P.at) || 1; h.panningModel = 'HRTF'; h.distanceModel = 'linear'; h.rolloffFactor = 0; h.positionX.value = P.at[0] / l; h.positionY.value = P.at[1] / l; h.positionZ.value = P.at[2] / l; p = h; this.heroes++; } else { const q = c.createStereoPanner(); q.pan.value = clamp(pan, -1, 1) * .85; p = q; }
    lp.connect(p); p.connect(this.fx); const e = c.createGain(); e.gain.value = echo * smooth(10, 140, d) * 1.6; lp.connect(e); e.connect(this.far); return g; }

  /** the voice of an animal, by kind */
  animal(kind: string, pan: number, d: number, /** only talking among themselves */ calm = false) { if (!this.on) return; const S = (v: number, dull = 1, echo = .35) => this.spot(pan, d, calm ? v * .6 : v, dull, echo), t = Math.min(.8, d / 340);
    switch (kind) {
      case 'elephant': if (calm || rnd() < .3) this.once('rumble', S(1.3, 1, .15), { at: t }); else this.any('trumpet', S(1.5), { at: t, vary: .04 }); break;
      case 'calf': this.any('trumpet', S(.8), { at: t, rate: 1.28 }); break;
      case 'stag': case 'hind': { const o = S(1.5); let a = t; for (let i = 0, n = 2 + (rnd() * 3 | 0); i < n; i++) a += this.any('chital', o, { at: a, vary: .03 }) + .5 + rnd() * .9; break; }
      case 'chinkara': this.any('blow', S(.6), { at: t, rate: 1.45 }); break;
      case 'nilgai': this.any('blow', S(.8), { at: t, rate: 1.1 }); break;
      case 'gaur': this.any('blow', S(1.3), { at: t, rate: .78 }); break;
      case 'rhino': { const o = S(1.4); this.any('blow', o, { at: t + this.any('blow', o, { at: t, rate: .72 }) + .1, rate: .7 }); break; }
      case 'boar': { const o = S(1); this.any('pig', o, { at: t + this.any('pig', o, { at: t, rate: .82 }) * .9, rate: .86 }); break; }
      case 'bear': this.once('growl', S(.9), { at: t, rate: .86 }); break;
      case 'leopard': this.once('leopard', S(1.1), { at: t }); break;
      case 'peacock': case 'peahen': { const o = S(1.1, 1, .5); let a = t; for (let i = 0, n = 1 + (rnd() * 3 | 0); i < n; i++) a += this.any('peacock', o, { at: a, vary: .02 }) + .25 + rnd() * .5; break; }
      case 'tigress': if (d < 60) this.once('growl', S(1.3), { at: t, vary: .03 }); else this.any('tiger', S(2.2, 1, .8), { at: t, vary: .03 }); break;
    } }
  /** deer that have seen the tigress: chital, sambar or barking deer */
  alarm(pan: number, d: number) { if (!this.on) return; const k = rnd(); if (k < .5) { this.animal('stag', pan, d); return; } const o = this.spot(pan, d, 1.6, 1, .5), n = k < .75 ? 'sambar' : 'muntjac'; let a = 0; for (let i = 0, N = 1 + (rnd() * 3 | 0); i < N; i++) a += this.any(n, o, { at: a, vary: .03 }) + .8 + rnd() * 1.4; }
  trumpet(pan: number, d: number) { if (this.on) this.any('trumpet', this.spot(pan, d, 1.5), { vary: .04 }); }
  growl(pan: number, d: number) { if (this.on) this.once('growl', this.spot(pan, d, 1.2, 1, .5), { vary: .02 }); }
  shot(pan: number, d: number) { if (!this.on) return; if (d < 40) this.once('shot', this.fx, { gain: 1, vary: .02 }); else this.once('shotfar', this.spot(pan, d, 3.4, 1, .8), { at: d / 340, vary: .03 }); }
  horn() { if (this.on) this.once('horn', this.fx, { gain: .8, vary: 0 }); }
  shutter() { if (this.on) this.once('shutter', this.master, { gain: .6, vary: .03 }); }
  winch() { if (!this.on) return; const c = this.c!, s = this.source('winch'), g = c.createGain(), t = c.currentTime; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.5, t + .1); g.gain.setTargetAtTime(0, t + 1.3, .12); s.playbackRate.setValueAtTime(.7, t); s.playbackRate.linearRampToValueAtTime(1, t + .3); s.connect(g); g.connect(this.fx); s.start(t, EDGE); s.stop(t + 2.2); this.log.push('winch'); }
  /** the forest radio opening */
  radio() { if (this.on) this.once('walkie0', this.vo, { gain: .8, vary: 0 }); }
  /** a singing bowl, struck: two rising strokes for good news, one low one for bad */
  chime(up: boolean) { if (!this.on) return; if (up) { this.once('bowl', this.vo, { gain: .34, vary: 0 }); this.once('bowl', this.vo, { gain: .30, rate: 1.335, at: .2, vary: 0 }); } else this.once('bowl', this.vo, { gain: .38, rate: .667, vary: 0 }); }
  /** another vehicle's engine; revs 0 stops it */
  motor(revs: number, pan = 0, d = 0) { if (!this.on) return; const c = this.c!; let m = this.bikeLoop; if (!revs) { if (m) { this.set(m.g.gain, 0, .15); m.s.stop(c.currentTime + 1); for (const q of [m.g.gain, m.s.playbackRate, m.f.frequency, m.p.pan]) this.last.delete(q); this.bikeLoop = null; } return; } if (!m) { const s = this.source('bike'), g = c.createGain(), f = c.createBiquadFilter(), p = c.createStereoPanner(); g.gain.value = 0; f.type = 'lowpass'; s.connect(f); f.connect(g); g.connect(p); p.connect(this.fx); s.start(0, EDGE); m = this.bikeLoop = { s, g, f, p }; this.log.push('bike'); } this.set(m.s.playbackRate, .85 + revs * 1.05, .09); this.set(m.g.gain, (.35 + .45 * revs) / (1 + d / 28), .1); this.set(m.f.frequency, lerp(9000, 1100, smooth(10, 220, d)), .1); this.set(m.p.pan, clamp(pan, -1, 1) * .8, .1); }

  // ---- ambience: three CC0 tracks (menu / night / chase) that crossfade with the state
  music(t: string | null) {
    if (!this.c) { this.musWant = t; return; }
    this.musWant = t;
    if (!this.musOn) t = null;
    if (this.musNow && this.musNow.t !== t) {
      const g = this.musNow.g, s = this.musNow.s;
      try { g.gain.setTargetAtTime(0, this.c.currentTime, .6); setTimeout(() => { try { s.stop(); s.disconnect(); } catch { /* already gone */ } }, 2500); } catch { /* noop */ }
      this.musNow = null;
    }
    if (!t) return;
    if (this.musNow && this.musNow.t === t) return;
    if (this.musLoading === t) return;
    this.musLoading = t;
    void (async () => {
      try {
        let b = this.musBuf[t];
        if (!b) { if (!this.musFetch) return; const raw = await this.musFetch('./s/mus_' + t + '.ogg'); if (this.musWant !== t || !this.musOn) return; b = await this.c!.decodeAudioData(raw); this.musBuf[t] = b; }
        if (this.musWant !== t || this.musNow || !this.musOn) return;
        const s = this.c!.createBufferSource(); s.buffer = b; s.loop = true;
        const g = this.c!.createGain(); g.gain.value = 0;
        s.connect(g); g.connect(this.musD); s.start();
        g.gain.setTargetAtTime(.34, this.c!.currentTime, 1.4);
        this.musNow = { s, g, t };
      } catch { /* silent */ } finally { if (this.musLoading === t) this.musLoading = null; }
    })();
  }

  /** Says a line if it was recorded: `parts` when it is put together from pieces. Gives back its length in seconds, 0 when there is only the caption. */
  say(who: string, text: string, parts?: string[], pan = 0): number { this.hush(); const wait = who === 'radio' && this.on ? .62 : 0; if (wait) this.radio(); const c = this.c, K = (parts ?? [text]).map(p => VOICE[`${who}|${p}`]); if (!this.on || !c || !this.vol || !this.voOn || !this.words || K.some(k => !k)) return 0; const gap = who === 'radio' ? .12 : .16, len = K.reduce((a, k) => a + k[2] + gap, wait - gap), mine = this.token = {}, asked = performance.now();
    void this.words.then(async w => { if (!w) return; const B = await Promise.all(K.map(([o, l]) => c.decodeAudioData(w.slice(o, o + l)))); if (this.token !== mine || performance.now() - asked > 2500) return; const p = c.createStereoPanner(); p.pan.value = pan; p.connect(this.vo); let t = c.currentTime + .03 + Math.max(0, wait - (performance.now() - asked) / 1000); for (const b of B) { const s = c.createBufferSource(); s.buffer = b; s.connect(p); s.start(t); this.speaking.push(s); t += b.duration + gap; } this.spoke = t - gap; if (this.log.push(`${who}: ${text}`) > 60) this.log.shift(); if (who === 'radio') this.once('walkie1', this.vo, { gain: .7, at: t - c.currentTime, vary: 0 }); }).catch(() => undefined); return len; }
  private token: object = {};
  /** stops whoever is speaking */
  hush() { this.token = {}; for (const s of this.speaking) try { s.stop(); } catch { /* it had already ended */ } this.speaking = []; this.spoke = 0; }
  setVol() { if (this.c) this.master.gain.setTargetAtTime(this.vol, this.c.currentTime, .1); }
  pause(p: boolean) { if (this.c instanceof AudioContext) void (p ? this.c.suspend() : this.c.resume()); }
}
