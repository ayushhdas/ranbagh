// Work in the forest: what is offered, what is running, and what Raghu can get down and do. Each kind of job lives in jobkinds.ts.
import type { Game } from './main'; import type { Shot } from './photo'; import type { Family } from './wild'; import type { Beast } from './beast'; import type { Mark, Place } from './map'; import type { P2 } from './roads'; import { SEAT } from './people'; import { START, make, type JobKind, KINDS_OF_WORK } from './jobkinds';
export interface Job { kind: JobKind; title: string; brief: string; /** the recorded pieces of the brief */ said?: string[]; pay: number; rep: number; at: P2; r: number; data?: unknown }
/** a job that is being done now */
export interface Live { goal(): [string, string]; marks(): Mark[]; update(dt: number): void; photo?(s: Shot): void; shot?(b: Beast | null, where: string, d: number): void; seen?(f: Family, b: Beast): void; horn?(): void; end?(): void; bar?(): [string, number] | null; /** rounds left, when a rifle is allowed */ rifle?(): number }
export const DIRS = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west'];
export const RANKS: [number, string, string][] = [[0, 'Newcomer', ''], [15, 'Friend of the forest', 'The department will now sell you a hunting licence for crop raiders.'], [40, 'Forest volunteer', 'You may put a foot patrol in the forest.'], [80, 'Honorary warden', 'Guests pay 20% more to ride with a warden.'], [140, 'Guardian of Ranbagh', 'Nobody has ever held a higher rank here.']];
export const rankOf = (rep: number) => { let k = 0; RANKS.forEach((r, i) => { if (rep >= r[0]) k = i; }); return k; };
export class Jobs {
  static make = make;
  live: Live | null = null; job: Job | null = null; /** finished this morning */ done: { title: string; pay: number }[] = []; board: Job[] = []; expDay = -1; expCool = 0; private idle = 0; call: Job | null = null; private callT = 0; private last: JobKind[] = []; private errand: { to: P2; act: string; secs: number; then: () => void; stage: number; t: number } | null = null; private after: { t: number; f: () => void }[] = []; /** families brought in for a job, sent home at the end of the day */ guests: Family[] = [];
  constructor(public g: Game) {}
  get s() { return this.g.day.s; }
  /** the notice board in camp */
  fresh() { const s = this.s; this.board = []; const L = KINDS_OF_WORK.filter(k => k !== 'hideout' && k !== 'expedition').sort(() => Math.random() - .5); if (s.clues >= 3) { const j = make('hideout', this); if (j) this.board.push(j); } for (const k of L) { if (this.board.length >= 4) break; const j = make(k, this); if (j) this.board.push(j); } const ex = make('expedition', this); if (ex && !this.board.some(b => b.kind === 'expedition')) { if (this.board.length) this.board[Math.min(3, this.board.length - 1)] = ex; else this.board.push(ex); } }
  /** start over: a new morning */
  clear() { this.drop(); this.done = []; this.idle = 0; this.call = null; this.last = []; this.after = []; for (const f of this.guests) this.g.wild.remove(f); this.guests = []; this.g.r.props = []; if (this.errand) this.errand = null; }
  take(j: Job) { this.drop(); this.call = null; this.job = j; this.last.push(j.kind); this.live = START(j, this); this.idle = 0; this.g.day.flash(j.title, j.brief); }
  private drop() { const l = this.live; this.live = null; this.job = null; l?.end?.(); this.g.day.actions('job', null); this.g.day.actions('call', null); if (this.g.aiming) this.g.mode('leave'); }
  /** give up a job that was accepted */
  quit() { if (!this.job) return; this.g.day.say('guard', 'All right. Someone else will have to go.'); this.g.day.standing(-1); this.drop(); }
  finish(ok: boolean, title: string, text: string, pay = this.job?.pay ?? 0, rep = this.job?.rep ?? 0) { const j = this.job; if (!j) return; const D = this.g.day, s = this.s; this.drop(); this.idle = -14; if (ok) { s.money += pay; s.jobs++; this.done.push({ title: j.title, pay }); D.standing(rep); this.g.snd.chime(true); D.flash(title, `${text} ${pay ? D.rs(pay) + ' paid' : ''}${rep > 0 ? `${pay ? ', ' : ''}+${rep} standing` : ''}.`.trim(), 7); } else { if (rep < 0) D.standing(rep); this.g.snd.chime(false); D.flash(title, text, 7); } D.save(); }
  /** do something a little later */
  later(t: number, f: () => void) { this.after.push({ t, f }); }
  // ---- helpers the jobs share
  dir(x: number, z: number) { const p = this.g.car.p; return DIRS[Math.round(((Math.atan2(x - p[0], -(z - p[2])) / (2 * Math.PI)) + 1) * 8) % 8]; }
  dist(x: number, z: number) { const p = this.g.car.p; return Math.hypot(x - p[0], z - p[2]); }
  /** "240 m to the north-east" */
  way(x: number, z: number) { const d = this.dist(x, z); return `${d < 60 ? Math.round(d / 5) * 5 : Math.round(d / 10) * 10} m to the ${this.dir(x, z)}`; }
  /** left or right of the camera, and how far, for sounds */
  pan(x: number, z: number): [number, number] { const v = this.g.cam.view, a = x - v.p[0], b = z - v.p[2], d = Math.hypot(a, b) || 1; return [(a * v.r[0] + b * v.r[2]) / d, d]; }
  /** open ground near a point, between a and b metres from the nearest track */
  open(x: number, z: number, r: number, a = 3, b = 14, tries = 120): P2 | null { const w = this.g.r.w; for (let n = 0; n < tries; n++) { const u = Math.random() * 6.283, d = Math.sqrt(Math.random()) * r, p: P2 = [x + Math.cos(u) * d, z + Math.sin(u) * d]; if (Math.max(Math.abs(p[0]), Math.abs(p[1])) > 465 || w.shore(...p) < 6) continue; const q = w.road(...p); if (q < a || q > b) continue; if (Math.abs(w.height(p[0] + 1.5, p[1]) - w.height(p[0] - 1.5, p[1])) > .9 || Math.abs(w.height(p[0], p[1] + 1.5) - w.height(p[0], p[1] - 1.5)) > .9) continue; let ok = true; w.near(p[0], p[1], o => { if (Math.hypot(o[0] - p[0], o[1] - p[1]) < o[2] + .8) ok = false; }); if (ok) return p; } return null; }
  /** the recorded words for the nearest named place */
  spoken(x: number, z: number) { let b = 1e9, s = ''; for (const p of this.g.chart.places) { const d = Math.hypot(p.x - x, p.z - z); if (d < b) { b = d; s = p.said; } } return '~' + s; }
  /** the named place nearest to a point */
  where(x: number, z: number) { let b = 1e9, o: Place | null = null; for (const p of this.g.chart.places) { const d = Math.hypot(p.x - x, p.z - z); if (d < b) { b = d; o = p; } } return b < 45 ? `at ${o!.said}` : b < 130 ? `near ${o!.said}` : `${DIRS[Math.round(((Math.atan2(x - o!.x, -(z - o!.z)) / 6.2832) + 1) * 8) % 8]} of ${o!.said}`; }
  get busy() { return !!this.errand; }
  /** Raghu climbs down, walks over, does something with his hands and comes back */
  send(to: P2, act: string, secs: number, then: () => void) { const g = this.g, e = g.crowd.all.guard; if (!e || this.errand) return; const c = g.car, h = c.heading, W = (x: number, z: number): P2 => [c.p[0] + x * Math.cos(h) - z * Math.sin(h), c.p[2] + x * Math.sin(h) + z * Math.cos(h)], dx = to[0] - c.p[0], dz = to[1] - c.p[2], lx = dx * Math.cos(h) + dz * Math.sin(h), lz = -dx * Math.sin(h) + dz * Math.cos(h); const a = W(-1.35, .35); e.stand(a[0], a[1], -h + Math.PI / 2 * 3); e.idle = ['stand']; e.pace = 1.75; const path: P2[] = []; if (lx > -.9) { const s = lz < 0 ? -2.9 : 2.9; path.push(W(-1.4, s)); if (lx > 1) path.push(W(1.4, s)); } const f = path.length ? path[path.length - 1] : a, L = Math.hypot(to[0] - f[0], to[1] - f[1]) || 1, k = Math.max(0, L - .85) / L; path.push([f[0] + (to[0] - f[0]) * k, f[1] + (to[1] - f[1]) * k]); this.errand = { to, act, secs, then, stage: 0, t: 0 }; e.walk(path, Math.atan2(to[0] - f[0], to[1] - f[1]), () => { const E = this.errand; if (!E) return; E.stage = 1; E.t = E.secs; e.act(E.act, E.secs + .6, .2); }); (this.errand as unknown as { back: P2[] }).back = [...path.slice(0, -1).reverse(), a]; }
  private errands(dt: number) { const E = this.errand; if (!E) return; const e = this.g.crowd.all.guard; E.t -= dt; if (E.stage === 1 && E.t <= 0) { E.stage = 2; E.then(); e.stop(); e.pace = 1.9; e.walk((E as unknown as { back: P2[] }).back, null, () => { this.errand = null; e.sit(SEAT.guard); e.idle = ['sit', 'sitlook']; }); E.t = 14; } else if (E.stage === 2 && E.t <= 0) { this.errand = null; e.sit(SEAT.guard); e.idle = ['sit', 'sitlook']; } else if (E.stage === 0 && E.t < -16) { E.stage = 1; E.t = 0; } }
  // ---- every frame of a drive without guests
  update(dt: number) {
    this.errands(dt); for (const a of [...this.after]) if ((a.t -= dt) <= 0) { this.after.splice(this.after.indexOf(a), 1); a.f(); }
    if (this.live) { this.live.update(dt); return; } if (this.g.campaign?.active) return; if (this.g.test || this.g.cam.mode === 'photo') return; this.expCool = Math.max(0, this.expCool - dt); this.idle += dt;
    // the radio: another job when you have nothing to do; with guests aboard, only the expedition rides along
    if (this.call) { if ((this.callT -= dt) < 0) { if (this.call.kind === 'expedition') this.expCool = 300; this.call = null; this.g.day.actions('call', null); this.idle = 0; } return; }
    if (this.g.day.party) { if (this.idle > 35 && this.expDay !== this.s.day && this.expCool <= 0) { this.idle = 0; const j = make('expedition', this); if (j) { this.call = j; this.callT = 30; this.g.day.say('radio', j.brief, j.said); this.g.day.actions('call', [[`Take it: ${j.title.toLowerCase()}`, () => this.take(j)], ['Not now', () => { this.call = null; this.expCool = 300; this.idle = 0; this.g.day.actions('call', null); }]]); } } return; }
    if (this.idle > 24 && this.g.wild.loaded > 8) { this.idle = 0; const pool = KINDS_OF_WORK.filter(k => k !== 'hideout' && k !== this.last[this.last.length - 1] && k !== this.last[this.last.length - 2]).sort(() => Math.random() - .5); if (this.s.clues >= 3) pool.unshift('hideout'); for (const k of pool) { const j = make(k, this); if (!j) continue; this.call = j; this.callT = 26; this.g.day.say('radio', j.brief, j.said); this.g.day.actions('call', [[`Take it: ${j.title.toLowerCase()}`, () => this.take(j)], ['Not now', () => { this.call = null; this.idle = 0; this.g.day.actions('call', null); }]]); break; } }
  }
  goal(): [string, string] { if (this.live) return this.live.goal(); return this.call ? [this.call.title, `${this.g.day.rs(this.call.pay)} from the forest office`] : ['The forest is yours', this.done.length ? 'Another job will come over the radio, or drive back to camp' : 'Explore. Work will come over the radio']; }
  marks(): Mark[] { return this.live ? this.live.marks() : this.call ? [{ x: this.call.at[0], z: this.call.at[1], label: this.call.title, tone: 'info' }] : []; }
}
