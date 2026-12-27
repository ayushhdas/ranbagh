// Two poachers and their motorbike: they stand by it, ride off along the tracks when they hear the jeep, and give up when they are boxed in.
import { clamp, compose, damp, m4, mul, qaxis, qmul, smooth, wrap, type M4, type V3 } from './math'; import type { World } from './world'; import type { Roads } from './roads'; import { SEAT, type Crowd } from './people'; import type { Car } from './car';
const TURN = compose(m4(), [0, 0, 0], [0, 1, 0, 0]);
export type BikeState = 'wait' | 'ride' | 'caught' | 'gone';
export class Bike {
  p: V3 = [0, 0, 0]; yaw = 0; speed = 0; state: BikeState = 'wait'; W: M4 = m4(); private ride: M4 = m4(); private path: number[] = []; private s = 0; private lean = 0; private pitch = 0; /** 0 to 1: how nearly they are caught */ hold = 0; /** seconds out of reach */ lost = 0; prop: { m: string; W: M4 }; block: number[]; private mount = 0; dist = 1e3; ran = 0; /** how fast they dare to ride */ nerve = 1;
  constructor(private w: World, private roads: Roads, private crowd: Crowd, public men: [string, string], x: number, z: number, yaw: number) {
    this.p = [x, w.height(x, z), z]; this.yaw = yaw; this.prop = { m: 'motor', W: this.W }; this.block = [x, z, .7, .6]; const s = Math.sin(yaw), c = Math.cos(yaw);
    men.forEach((id, i) => { const e = crowd.all[id]; if (!e) return; const a = i ? -1.25 : 1.15, b = i ? -.5 : .5; e.stand(x + c * a + s * b, z - s * a + c * b, Math.atan2(-c * a, s * a) + (i ? .5 : -.4)); e.idle = ['stand', 'stand2', 'look']; e.mood = 0; e.look = null; e.camera = false; }); this.place(0);
  }
  /** they have heard you: onto the bike and away */
  flee(car: Car) { if (this.state !== 'wait') return; this.state = 'ride'; this.mount = 1.5; this.route(car); }
  private route(car: Car) {
    const R = this.roads, a = R.near(this.p[0], this.p[2]); let best: number[] = [], bs = -1e9; const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw);
    for (let i = 0; i < 9; i++) { const b = Math.random() * R.n.length | 0, q = R.n[b], d = Math.hypot(q[0] - this.p[0], q[1] - this.p[2]); if (d < 220) continue; const p = R.path(a, b, { x: car.p[0], z: car.p[2], r: 70 }); if (p.length < 12) continue; const n = R.n[p[Math.min(3, p.length - 1)]], l = Math.hypot(n[0] - this.p[0], n[1] - this.p[2]) || 1, ahead = this.speed > 2 ? ((n[0] - this.p[0]) * fx + (n[1] - this.p[2]) * fz) / l : 0; const sc = ahead * 260 + Math.min(R.len(p), 900) * .2 + Math.hypot(n[0] - car.p[0], n[1] - car.p[2]) * 1.5 + Math.random() * 60; if (sc > bs) { bs = sc; best = p; } }
    this.path = best.length ? best : [a]; this.s = 0;
  }
  private place(dt: number) {
    const w = this.w, s = Math.sin(this.yaw), c = Math.cos(this.yaw), y0 = w.height(this.p[0] - s * .85, this.p[2] - c * .85), y1 = w.height(this.p[0] + s * .85, this.p[2] + c * .85); const pt = Math.atan2(y1 - y0, 1.7), y = (y0 + y1) / 2; this.pitch = dt ? damp(this.pitch, pt, 12, dt) : pt; this.p[1] = dt ? damp(this.p[1], y, 16, dt) : y;
    const stand = this.state === 'wait' || this.state === 'caught' ? .17 : 0; compose(this.W, [this.p[0], this.p[1], this.p[2]], qmul(qaxis(0, 1, 0, this.yaw), qmul(qaxis(1, 0, 0, -this.pitch), qaxis(0, 0, 1, this.lean + stand)))); mul(this.ride, this.W, TURN); this.block[0] = this.p[0]; this.block[1] = this.p[2];
  }
  update(dt: number, car: Car) {
    const dx = car.p[0] - this.p[0], dz = car.p[2] - this.p[2], d = this.dist = Math.hypot(dx, dz); if (this.state === 'gone') return; if (this.state === 'wait' || this.state === 'caught') { this.speed = damp(this.speed, 0, 5, dt); this.place(dt); return; }
    if (this.mount > 0) { this.mount -= dt; if (this.mount <= .7) this.men.forEach((id, i) => { const e = this.crowd.all[id]; if (e && !e.seat) { e.sit(SEAT[i ? 'pillion' : 'rider'], this.ride); e.idle = ['sit']; e.look = null; e.mood = -.5; } }); if (this.mount > 0) { this.place(dt); return; } }
    this.ran += dt; const R = this.roads; let k = Math.floor(this.s); if (k >= this.path.length - 2) { this.route(car); k = 0; } const at = (u: number): [number, number] => { const i = clamp(Math.floor(u), 0, this.path.length - 1), j = Math.min(i + 1, this.path.length - 1), f = clamp(u - i), a = R.n[this.path[i]], b = R.n[this.path[j]]; return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; };
    // aim a few metres ahead on the track; ease off for bends; ride harder when the jeep is close
    const A = at(this.s + .75 + this.speed * .07), B = at(this.s + 2.2 + this.speed * .22), h = Math.atan2(A[0] - this.p[0], A[1] - this.p[2]), e = wrap(h - this.yaw), bend = Math.abs(wrap(Math.atan2(B[0] - A[0], B[1] - A[1]) - this.yaw)); const push = 1.06 - .22 * smooth(35, 130, d); let v = 12.2 * this.nerve * push * (1 - .52 * smooth(.25, 1.3, bend)) * (1 - .22 * smooth(1.6, 4, this.w.road(this.p[0], this.p[2])));
    // the jeep right across the track in front of them
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), ahead = dx * s + dz * c, side = Math.abs(dx * c - dz * s); if (ahead > 0 && ahead < 9 && side < 2.6 && Math.abs(car.speed) < 4) { v = 0; this.hold = Math.min(1, this.hold + dt * .7); }
    this.speed = damp(this.speed, v, v < this.speed ? 2.4 : 1.1, dt); this.yaw += clamp(e * 3.2, -1.9, 1.9) * dt * Math.min(1, this.speed / 2.5 + .15); this.p[0] += Math.sin(this.yaw) * this.speed * dt; this.p[2] += Math.cos(this.yaw) * this.speed * dt; this.lean = damp(this.lean, clamp(-e * this.speed * .10, -.42, .42), 5, dt);
    for (let q = 0; q < 4; q++) { const n = Math.floor(this.s), a = R.n[this.path[Math.min(n, this.path.length - 1)]], b = R.n[this.path[Math.min(n + 1, this.path.length - 1)]], ux = b[0] - a[0], uz = b[1] - a[1], L = ux * ux + uz * uz || 1, t = ((this.p[0] - a[0]) * ux + (this.p[2] - a[1]) * uz) / L; if (t >= 1 && n < this.path.length - 1) this.s = n + 1; else { this.s = Math.max(this.s, n + clamp(t, 0, .999)); break; } }
    this.place(dt); this.hold = clamp(this.hold + dt * (d < 9 ? .30 : d < 13 ? .10 : -.12)); this.lost = d > 190 ? this.lost + dt : Math.max(0, this.lost - dt * 2); if (this.hold >= 1) this.stop(car); else if (this.lost > 11) this.leave();
  }
  private stop(car: Car) { this.state = 'caught'; this.lean = 0; const s = Math.sin(this.yaw), c = Math.cos(this.yaw); this.men.forEach((id, i) => { const e = this.crowd.all[id]; if (!e) return; const a = i ? -1.1 : 1.05, b = i ? -.55 : .1; e.stand(this.p[0] + c * a + s * b, this.p[2] - s * a + c * b, Math.atan2(car.p[0] - this.p[0], car.p[2] - this.p[2])); e.idle = ['stand2', 'stand']; e.mood = -1; e.act(i ? 'no' : 'sad', 6); }); }
  leave() { this.state = 'gone'; this.hide(); }
  hide() { for (const id of this.men) { const e = this.crowd.all[id]; if (e) { e.vis = false; e.seat = null; e.ride = null; } } }
}
