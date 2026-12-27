// How the land answers: one wind for everything, soil that remembers wheels and hooves, plants that part and spring back, rings on water.
import { gl, Prog, target, tri, drawInst, makeMesh, stat, type RT, type Mesh } from './gl'; import { clamp, smooth, type V3 } from './math'; import type { World } from './world'; import type { Car } from './car'; import type { Beast } from './beast';

// ---------------------------------------------------------------- wind
/** the way the wind blows; the shaders get it as wind.xy */
export const WIND: [number, number] = [.86, .51];
/** strength 0 to 1 of the gust passing a place. The same formula as gustAt() in shaders.ts: keep them equal */
export function gust(x: number, z: number, t: number) { const s = x * WIND[0] + z * WIND[1], c = -x * WIND[1] + z * WIND[0], a = Math.sin((s - 7 * t) * .115 + 1.5 * Math.sin(c * .041 + t * .09)), b = Math.sin((s - 5.4 * t) * .29 + 2.2 * Math.sin(c * .087 - t * .13) + a * .6); return smooth(-.55, .95, a * .62 + b * .38); }

// ---------------------------------------------------------------- soil
/** metres covered by the soil map, and its side in texels. It wraps round, so moving only clears the strip that comes into view */
export const SOIL = 48, SN = 512; const TX = SOIL / SN, STEP = 16 * TX, LOG = 16000, BATCH = 1024, DRY = 1.2;
const VS = `#version 300 es
precision highp float;layout(location=0) in vec2 aQ;layout(location=6) in vec4 iA;layout(location=7) in vec4 iB;out vec2 vQ;flat out vec4 vK;
void main(){float s=sin(iA.z),c=cos(iA.z),L=abs(iB.x);vec2 q=aQ*vec2(iA.w,L);vec2 p=iA.xy+vec2(q.x*c+q.y*s,-q.x*s+q.y*c);vQ=aQ;vK=iB;gl_Position=vec4(p/${SOIL}.*2.-1.,0.,1.);}`;
/* a wheel: flat floor, steep walls, fading along its length into the piece before and the piece after. A foot (length below zero): a round dent */
const FSS = `#version 300 es
precision highp float;in vec2 vQ;flat in vec4 vK;out vec4 o;void main(){float a=vK.x<0.?1.-smoothstep(.35,1.,length(vQ)):(1.-smoothstep(.28,1.,abs(vQ.x)))*(1.-abs(vQ.y));o=vec4(vK.z,vK.w,0.,vK.y*a);}`;
const VSF = `#version 300 es
void main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}`;
export class Soil {
  rt!: RT; cx = 0; cz = 0; private stamp!: Prog; private dry!: Prog; private quad!: Mesh; private buf!: WebGLBuffer; private B = new Float32Array(BATCH * 8); private log = new Float32Array(LOG * 9); private at = 0; private len = 0; private fresh = 0; private blank = true; private dryT = 0; T = 0; on = true;
  /** compile with the other programs, before their done() */
  programs(P: Record<string, Prog>) { this.stamp = P.stamp = new Prog('stamp', VS, FSS); this.dry = P.dry = new Prog('dry', VSF, `#version 300 es\nprecision highp float;out vec4 o;void main(){o=vec4(0.,1./255.,0.,0.);}`); }
  build() { this.rt = target(SN, SN, gl.RG8); gl.bindTexture(gl.TEXTURE_2D, this.rt.c!.t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT); this.quad = makeMesh({ 0: [new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), 2] }, new Uint16Array([0, 1, 2, 1, 3, 2])); this.buf = gl.createBuffer()!; gl.bindBuffer(gl.ARRAY_BUFFER, this.buf); gl.bufferData(gl.ARRAY_BUFFER, this.B.byteLength, gl.STREAM_DRAW); }
  /** half: half the width. len: half the length, below zero for a round foot. a: how much one pass does, depth: how deep it can get, wet: damp soil */
  add(x: number, z: number, yaw: number, half: number, len: number, a: number, depth: number, wet: number) { this.log.set([x, z, yaw, half, len, a, depth, wet, this.T], this.at * 9); this.at = (this.at + 1) % LOG; this.len = Math.min(LOG, this.len + 1); this.fresh = Math.min(this.fresh + 1, LOG); }
  clear() { this.at = this.len = this.fresh = 0; this.blank = true; }
  /** depth and damp at a place, worked out from the marks themselves (tests use this) */
  read(x: number, z: number): [number, number] { let r = 0, g = 0; const L = this.log; for (let i = 0; i < this.len; i++) { const k = ((this.at - this.len + i + LOG) % LOG) * 9, dx = x - L[k], dz = z - L[k + 1], s = Math.sin(L[k + 2]), c = Math.cos(L[k + 2]), u = Math.abs(dx * c - dz * s) / L[k + 3], v = Math.abs(dx * s + dz * c) / Math.abs(L[k + 4]); if (u > 1 || v > 1) continue; const a = L[k + 5] * (L[k + 4] < 0 ? 1 - smooth(.35, 1, Math.hypot(u, v)) : (1 - smooth(.28, 1, u)) * (1 - v)); r += (L[k + 6] - r) * a; g += (L[k + 7] - g) * a; } return [r, g]; }
  /** draw a run of the log, but only what touches the box x0..x1, z0..z1 (world) */
  private draw(from: number, n: number, x0: number, x1: number, z0: number, z1: number) {
    const L = this.log, B = this.B; let k = 0; const flush = () => { if (!k) return; gl.bindBuffer(gl.ARRAY_BUFFER, this.buf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, B, 0, k * 8); drawInst(this.quad, this.buf, 0, k); k = 0; };
    for (let i = 0; i < n; i++) { const o = ((from + i + LOG) % LOG) * 9, x = L[o], z = L[o + 1], r = Math.hypot(L[o + 3], L[o + 4]); if (x < x0 - r || x > x1 + r || z < z0 - r || z > z1 + r) continue; const wet = Math.max(0, L[o + 7] - (this.T - L[o + 8]) / DRY / 255), tx = x - Math.floor(x / SOIL) * SOIL, tz = z - Math.floor(z / SOIL) * SOIL; for (let a = -1; a < 2; a++) { const X = tx + a * SOIL; if (X < -r || X > SOIL + r) continue; for (let b = -1; b < 2; b++) { const Z = tz + b * SOIL; if (Z < -r || Z > SOIL + r) continue; B.set([X, Z, L[o + 2], L[o + 3], L[o + 4], L[o + 5], L[o + 6], wet], k * 8); if (++k === BATCH) flush(); } } } flush();
  }
  /** bring the map up to date; usually one small draw, and nothing at all when nobody moved */
  update(x: number, z: number, dt: number) {
    this.T += dt; this.dryT += dt; if (!this.on) return; if (!this.stamp.ok || !this.dry.ok) return; const nx = Math.round(x / STEP) * STEP, nz = Math.round(z / STEP) * STEP, H = SOIL / 2, moved = this.blank || nx !== this.cx || nz !== this.cz; if (!moved && !this.fresh && this.dryT < DRY) return;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.rt.f); gl.viewport(0, 0, SN, SN); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.clearColor(0, 0, 0, 0); this.stamp.use(); const old = this.len - this.fresh, first = this.at - this.len; const blend = () => { gl.enable(gl.BLEND); gl.blendEquation(gl.FUNC_ADD); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); }; blend();
    if (moved) { const gx = Math.round((nx - this.cx) / STEP), gz = Math.round((nz - this.cz) / STEP), N = SN / 16; if (this.blank || Math.abs(gx) >= N || Math.abs(gz) >= N) { this.cx = nx; this.cz = nz; gl.clear(gl.COLOR_BUFFER_BIT); this.draw(first, old, nx - H, nx + H, nz - H, nz + H); this.blank = false; } else { gl.enable(gl.SCISSOR_TEST); const strip = (axis: number, w0: number) => { const t = ((Math.round(w0 / STEP) % N) + N) % N * 16; if (axis) gl.scissor(0, t, SN, 16); else gl.scissor(t, 0, 16, SN); gl.clear(gl.COLOR_BUFFER_BIT); const cx = this.cx, cz = this.cz; if (axis) this.draw(first, old, cx - H, cx + H, w0, w0 + STEP); else this.draw(first, old, w0, w0 + STEP, cz - H, cz + H); }; for (let i = 0; i < Math.abs(gx); i++) { const s = Math.sign(gx); this.cx += s * STEP; strip(0, s > 0 ? this.cx + H - STEP : this.cx - H); } for (let i = 0; i < Math.abs(gz); i++) { const s = Math.sign(gz); this.cz += s * STEP; strip(1, s > 0 ? this.cz + H - STEP : this.cz - H); } this.cx = nx; this.cz = nz; gl.disable(gl.SCISSOR_TEST); } }
    if (this.fresh) { this.draw(this.at - this.fresh, this.fresh, this.cx - H, this.cx + H, this.cz - H, this.cz + H); this.fresh = 0; }
    while (this.dryT > DRY) { this.dryT -= DRY; if (this.dryT > DRY * 4) this.dryT = 0; this.dry.use(); gl.blendEquation(gl.FUNC_REVERSE_SUBTRACT); gl.blendFunc(gl.ONE, gl.ONE); tri(); gl.blendEquation(gl.FUNC_ADD); } gl.disable(gl.BLEND); void stat;
  }
}

// ---------------------------------------------------------------- what moves presses the soil, the plants and the water
interface Push { x: number; z: number; t: number; a: number }
export class Feel {
  /** x, z, 1 / radius², strength: read by part() in the plant shaders */ imp = new Float32Array(16);
  /** x, z, age, strength: read by the water shader */ rip = new Float32Array(16);
  /** wet tyres, 0 to 1 */ damp = 0; /** splashes this frame, for the sound */ splash = 0; private trail: Push[] = [{ x: 0, z: 0, t: 9, a: 0 }, { x: 0, z: 0, t: 9, a: 0 }]; private tn = 0; private from: [number, number] = [1e4, 1e4]; private last: (V3 | null)[] = [null, null, null, null]; private ripT = 0; private rk = 0; private big: Beast | null = null; private bigA = 0; private drinkT = 0; T = 0;
  constructor(private w: World, public soil: Soil) {}
  ring(x: number, z: number, a: number) { let k = 0, m = 1e9; for (let i = 0; i < 4; i++) { const v = this.rip[i * 4 + 3] * Math.exp(-this.rip[i * 4 + 2] * 1.1); if (v < m) { m = v; k = i; } } if (m > a * .8) return; this.rip.set([x, z, 0, a], k * 4); }
  /** one hoof, paw or pad set down */
  foot(x: number, z: number, yaw: number, size: number, heavy: number) { const w = this.w, sh = w.shore(x, z); if (sh < -.2) return; const soft = Math.max(.35, smooth(1, 3, w.road(x, z))), wet = smooth(3.5, .4, sh); this.soil.add(x, z, yaw, size, -size * 1.15, clamp((.18 + heavy * .5) * soft + wet * .3), clamp(.25 + heavy * .6 + wet * .2), wet); }
  update(dt: number, car: Car, beasts: Beast[]) {
    this.T += dt; const w = this.w, v = Math.abs(car.speed), f = car.fwd; this.splash = 0;
    // ---- wheels on the ground
    let deepest = 0; car.wheels.forEach((q, i) => { const p = q.p, L = this.last[i]; if (!q.con) { if (L && Math.hypot(p[0] - L[0], p[2] - L[2]) > 1.3) this.last[i] = null; return; } const g = w.height(p[0], p[2]), deep = w.water(p[0], p[2]) - p[1]; if (deep > .02) deepest = Math.max(deepest, deep); if (!L || Math.hypot(p[0] - L[0], p[2] - L[2]) > 3) { this.last[i] = [...p]; return; } const dx = p[0] - L[0], dz = p[2] - L[2], l = Math.hypot(dx, dz); if (l < .42 && !(q.slip > 2 && l > .12)) return; this.last[i] = [...p]; if (p[1] > g + .6 || deep > .3) return; /* the bridge deck keeps no marks, deep water hides them */ const sh = w.shore(p[0], p[2]), soft = smooth(1.2, 3, w.road(p[0], p[2])), wet = Math.max(smooth(4.5, .3, sh), this.damp * .9), slip = clamp(q.slip * .12, 0, .3), load = clamp(q.load / 4200, .4, 1.6); this.soil.add((p[0] + L[0]) / 2, (p[2] + L[2]) / 2, Math.atan2(dx, dz), .26, l, clamp((.34 + .24 * soft + .3 * wet + slip) * (.4 + .6 * load), 0, .92), clamp(.42 + .3 * soft + .32 * wet + slip, 0, 1), wet); });
    this.damp = deepest > .02 ? Math.min(1, this.damp + dt * 3) : this.damp * Math.exp(-v * dt / 14);
    // ---- plants: under the jeep now, two places it has just left, and the nearest heavy animal
    const I = this.imp; I.set([car.p[0] + f[0] * .3, car.p[2] + f[2] * .3, 1 / (1.55 * 1.55), .9], 0); const D = clamp(v * .42, 1.5, 4.4); if (Math.hypot(car.p[0] - this.from[0], car.p[2] - this.from[1]) > D) { const far = Math.hypot(car.p[0] - this.from[0], car.p[2] - this.from[1]) > 12; this.from = [car.p[0], car.p[2]]; if (!far) { this.trail[this.tn] = { x: car.p[0] - f[0] * 1.2, z: car.p[2] - f[2] * 1.2, t: 0, a: clamp(.35 + v * .12, 0, 1) }; this.tn ^= 1; } }
    this.trail.forEach((q, i) => { q.t += dt; I.set([q.x, q.z, 1 / (1.5 * 1.5), q.a * Math.exp(-1.7 * q.t) * Math.cos(5.6 * q.t)], 4 + i * 4); });
    let b: Beast | null = null, bs = 0; for (const q of beasts) { if (q.d > 60 || q.dead || q.act === 'fly' || q.k.h < .85) continue; const s = q.k.r * (.25 + Math.min(q.speed, 3)) / (4 + q.d * .35); if (s > bs) { bs = s; b = q; } } if (b !== this.big) { this.bigA -= dt * 4; if (this.bigA <= 0) { this.big = b; this.bigA = 0; } } else this.bigA = Math.min(1, this.bigA + dt * 3); const B = this.big; if (B) { const r = B.k.r * B.sc * .82 + .15; I.set([B.p[0] + Math.sin(B.yaw) * r * .2, B.p[2] + Math.cos(B.yaw) * r * .2, 1 / (r * r), Math.max(0, this.bigA) * (.45 + .4 * smooth(.2, 1.5, B.speed) + .08 * Math.sin(this.T * 5.6) * smooth(.2, 1, B.speed))], 12); } else I.set([0, 0, 1, 0], 12);
    // ---- rings on water
    const R = this.rip; for (let i = 0; i < 4; i++) { R[i * 4 + 2] += dt; if (R[i * 4 + 2] > 6) R[i * 4 + 3] = 0; } this.ripT -= dt; if (deepest > .02 && v > .25 && this.ripT < 0) { this.ripT = clamp(.55 - v * .04, .22, .5); for (let n = 0; n < 4; n++) { const q = car.wheels[this.rk++ % 4]; if (q.con && w.water(q.p[0], q.p[2]) - q.p[1] > .02) { this.ring(q.p[0], q.p[2], clamp(.35 + v * .13, 0, 1.2)); this.splash = clamp(v / 6, .15, 1); break; } } }
    if ((this.drinkT -= dt) < 0) { this.drinkT = .4; let k: Beast | null = null, kd = 70; for (const q of beasts) { if (q.d < kd && !q.dead && q.act !== 'fly' && w.shore(q.p[0], q.p[2]) < q.k.r + .4) { k = q; kd = q.d; } } if (k) { const s = Math.sin(k.yaw), c = Math.cos(k.yaw), r = k.k.r * k.sc, x = k.p[0] + s * r * .8, z = k.p[2] + c * r * .8, inW = w.water(k.p[0], k.p[2]) - w.height(k.p[0], k.p[2]) > .02; if (inW && k.speed > .15) this.ring(k.p[0] + s * r * .5, k.p[2] + c * r * .5, clamp(.3 + r * .3)); else if (w.water(x, z) - w.height(x, z) > .02 && k.act === 'graze') { this.ring(x, z, .3); this.drinkT = 1.3; } } }
  }
}
