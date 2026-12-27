// World data and per-frame visibility: terrain quadtree, plant levels of detail, grass cells. No allocation in the hot path.
import { clamp, inside, smooth } from './math'; import { fetchBuf } from './gl';
/** half the side of the reserve, in metres */
export const HALF = 512; const CN = 16, CS = 64; /* plants are kept in 64 m squares, so most of the forest is skipped without looking at it */
export interface WorldJson { size: number; n: number; sun: number[]; water: { x: number; z: number; r: number; y: number }; river: { y: number; p: number[][] }; bridge: { x: number; z: number; y: number; d: [number, number] }; fords: [number, number][]; site: Record<string, [number, number, number]>; roads: Record<string, [number, number][]>; bamboo: number[][]; track: [number, number][]; trees: Record<string, number[][]>; shrubs: Record<string, number[][]>; rocks: number[][]; logs: number[][]; sticks: number[][]; far: number[][]; outer: { n: number; size: number }; camp: { y: number; park: [number, number, number]; spur: [number, number][]; obst: number[][] }; env: { sun: number[]; sky: number[]; sh: number[][]; skyw: number; skyh: number; envw: number; envh: number; envl: number; sunAz: number } }
/** one draw list: a slice of the shared instance buffer */
export interface List { key: string; lod: number; off: number; n: number }
interface Kind { key: string; a: Float32Array; at: Int32Array; far: number; n: number; r: number; cy: number; d0: number; d1: number; d2: number; lods: number }
export const TREES = ['sal', 'mahua', 'mango', 'raintree', 'bamboo'], SHRUBS = ['lantana', 'thorn'];
const MAXI = 12000;
export class World {
  h!: Uint16Array; rg!: Uint8Array; oh!: Float32Array; j!: WorldJson; kinds: Kind[] = []; inst = new Float32Array(MAXI * 8); lists: List[] = []; instN = 0; tiles = new Float32Array(500 * 4); tileN = 0; cells = new Float32Array(64 * 24 * 2); cellN = [0, 0, 0]; density = 1; lod = 1; eye: number[] = [0, 0, 0]; /** things that move or appear during the day */ extra: number[][] = []; far!: Float32Array; farN: number[] = []; obst: Map<number, number[][]> = new Map(); /** obstacles wider than a grid square */ big: number[][] = []; private vis = new Float64Array(CN * CN); private tmpI = [0, 1, 2].map(() => new Int32Array(MAXI)); private tmpF = [0, 1, 2].map(() => new Float32Array(MAXI)); half = 16.3;
  async load() { const [j, h, o, r] = await Promise.all([fetchBuf('./w/world.json'), fetchBuf('./w/h.bin'), fetchBuf('./w/oh.bin'), fetchBuf('./w/rg.bin')]); this.j = JSON.parse(new TextDecoder().decode(j)); this.h = new Uint16Array(h); this.oh = new Float32Array(o); this.rg = new Uint8Array(r); }
  setup(meta: Record<string, { rad: number; height: number }>, site: { obst: number[][]; bridge: number }) {
    this.half = site.bridge; /* the car follows the railings as one smooth guide (Car.rails), not as a row of posts */ { const B = this.j.bridge; site.obst = site.obst.filter(o => { const x = o[0] - B.x, z = o[1] - B.z; return Math.abs(x * B.d[0] + z * B.d[1]) > this.half + 1.5 || Math.abs(x * B.d[1] - z * B.d[0]) > 2.6; }); }
    const seed = (i: number) => { const s = Math.sin(i * 127.1 + 3.7) * 43758.5453; return s - Math.floor(s); };
    const cell = (t: number[]) => clamp(Math.floor((t[0] + HALF) / CS), 0, CN - 1) * CN + clamp(Math.floor((t[2] + HALF) / CS), 0, CN - 1);
    const mk = (key: string, L0: number[][], r: number, cy: number, d0: number, d1: number, d2: number, lods: number) => { const L = L0.map(t => [cell(t), t] as const).sort((p, q) => p[0] - q[0]).map(q => q[1]), at = new Int32Array(CN * CN + 1); for (const t of L) at[cell(t) + 1]++; for (let i = 0; i < CN * CN; i++) at[i + 1] += at[i]; const a = new Float32Array(L.length * 8); L.forEach((t, i) => { const [x, y, z, s, yaw] = t; a.set([x, y, z, s, Math.sin(yaw), Math.cos(yaw), 1, seed(i + key.length * 91)], i * 8); }); this.kinds.push({ key, a, at, far: lods === 3 ? 1e9 : d1 * 1.1, n: L.length, r, cy, d0, d1, d2, lods }); };
    for (const k of TREES) mk(k, this.j.trees[k], meta[k].rad * .72, meta[k].height * .5, k === 'raintree' ? 42 : 25, k === 'raintree' ? 150 : 105, 1e4, 3);
    for (const k of SHRUBS) mk(k, this.j.shrubs[k], 1.9, 1, 13, 85, 85, 2);
    for (const v of [0, 1]) mk(v ? 'rockB' : 'rockA', this.j.rocks.filter(r => r[0] === v).map(r => r.slice(1)), 1.8, .5, 22, 190, 190, 2);
    mk('log', this.j.logs.map(r => r.slice(1)), 3.2, .3, 16, 110, 110, 2); for (const v of [0, 1, 2]) mk('stick' + v, this.j.sticks.filter(r => r[0] === v).map(r => r.slice(1)), 1.2, .1, 9, 40, 40, 2);
    const F = [0, 1, 2].map(k => this.j.far.filter(f => f[0] === k)); this.far = new Float32Array(this.j.far.length * 8); let i = 0; F.forEach(L => { this.farN.push(L.length); for (const f of L) { this.far.set([f[1], f[2] - .5, f[3], f[4], Math.sin(f[5]), Math.cos(f[5]), 1, seed(i)], i * 8); i++; } });
    // collision: trunks, rocks and logs as circles
    const TR: Record<string, number> = { sal: .20, mahua: .30, mango: .28, raintree: .62, bamboo: .85 }; for (const k of TREES) for (const t of this.j.trees[k]) this.addO(t[0], t[2], TR[k] * t[3], 1); for (const r of this.j.rocks) if (r[4] > .55) this.addO(r[1], r[3], .62 * r[4], 1); for (const l of this.j.logs) for (const d of [-1.1, 0, 1.1]) this.addO(l[1] + Math.cos(l[5]) * d * l[4], l[3] - Math.sin(l[5]) * d * l[4], .3 * l[4], .5); for (const k of SHRUBS) for (const s of this.j.shrubs[k]) this.addO(s[0], s[2], .9 * s[3], 0); for (const o of [...this.j.camp.obst, ...site.obst]) this.addO(o[0], o[1], o[2], 1);
    // smaller camp furniture: fire ring, tea table, notice board, drums, cans, crates
    for (const [x, z, r] of [[147.2, 124.6, .85], [133.4, 129.4, 1.35], [132.3, 123.6, .5], [127.6, 126.5, .55], [132.3, 117.0, .55], [130.6, 117.0, .55], [133.8, 116.7, .3], [152.2, 122.6, .55], [130.6, 136.8, .9]]) this.addO(x, z, r, .8);
  }
  private addO(x: number, z: number, r: number, hard: number) { if (r > 4) { this.big.push([x, z, r, hard]); return; } const k = (x + HALF >> 3) * 128 + (z + HALF >> 3); let a = this.obst.get(k); if (!a) this.obst.set(k, a = []); a.push([x, z, r, hard]); }
  /** leaf cards of every plant kind, for asking what stands between the lens and an animal */
  leaf: Record<string, { p: Float32Array; i: Uint16Array }> = {};
  /** how much of the line from a to b gets through leaves, 0 to 1: the real cards of the plants along it, each about half holes. Only for single questions such as a photograph, not for every frame */
  leaves(a: number[], b: number[]) {
    const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], L2 = dx * dx + dz * dz || 1; let open = 1;
    for (const K of this.kinds) { const m = this.leaf[K.key]; if (!m) continue; const A = K.a, P = m.p, I = m.i, far = K.r * 1.5;
      for (let q = 0; q < K.n * 8; q += 8) { const px = A[q] - a[0], pz = A[q + 2] - a[2], t0 = clamp((px * dx + pz * dz) / L2, 0, 1), s = A[q + 3]; if (Math.hypot(px - dx * t0, pz - dz * t0) > far * s) continue;
        /* the line in the plant's own space */ const S = A[q + 4], C = A[q + 5], ox = (-px * C + pz * S) / s, oz = (-px * S - pz * C) / s, oy = (a[1] - A[q + 1]) / s, ex = (dx * C - dz * S) / s, ez = (dx * S + dz * C) / s, ey = dy / s;
        for (let i = 0; i < I.length; i += 3) { const u = I[i] * 3, v = I[i + 1] * 3, w = I[i + 2] * 3, x1 = P[v] - P[u], y1 = P[v + 1] - P[u + 1], z1 = P[v + 2] - P[u + 2], x2 = P[w] - P[u], y2 = P[w + 1] - P[u + 1], z2 = P[w + 2] - P[u + 2]; const hx = ey * z2 - ez * y2, hy = ez * x2 - ex * z2, hz = ex * y2 - ey * x2, det = x1 * hx + y1 * hy + z1 * hz; if (Math.abs(det) < 1e-9) continue; const f = 1 / det, sx = ox - P[u], sy = oy - P[u + 1], sz = oz - P[u + 2], U = f * (sx * hx + sy * hy + sz * hz); if (U < 0 || U > 1) continue; const qx = sy * z1 - sz * y1, qy = sz * x1 - sx * z1, qz = sx * y1 - sy * x1, V = f * (ex * qx + ey * qy + ez * qz); if (V < 0 || U + V > 1) continue; const t = f * (x2 * qx + y2 * qy + z2 * qz); if (t > .001 && t < 1) open *= .5; } if (open < .02) return 0; } }
    return open; }
  near(x: number, z: number, f: (o: number[]) => void) { const i = x + HALF >> 3, j = z + HALF >> 3; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const L = this.obst.get((i + a) * 128 + j + b); if (L) for (const o of L) f(o); } for (const o of this.big) f(o); for (const o of this.extra) f(o); }
  /** ground height; on the bridge, the height of its deck. The jeep passes its own height: it can also drive below the bridge, and its railings keep it on the deck */
  height(x: number, z: number, from?: number) { const n = this.j.n, fx = clamp((x + HALF) * 2, 0, n - 1.001), fz = clamp((z + HALF) * 2, 0, n - 1.001), i = fx | 0, j = fz | 0, a = fx - i, b = fz - j, k = j * n + i, h = this.h, g = ((h[k] * (1 - a) + h[k + 1] * a) * (1 - b) + (h[k + n] * (1 - a) + h[k + n + 1] * a) * b) / 640 - 20; const B = this.j.bridge, dx = x - B.x, dz = z - B.z; if (dx * dx + dz * dz < 300) { const u = Math.abs(dx * B.d[0] + dz * B.d[1]), v = Math.abs(dx * B.d[1] - dz * B.d[0]); if (u < this.half && (from === undefined ? v < 2.3 : v < 3.4 && from > B.y - 1.3)) return Math.max(g, B.y); } return g; }
  /** one channel of the 2 m ground map, smoothly read */
  private map(x: number, z: number, c: number) { const fx = clamp((x + HALF) * .5, 0, 511.99), fz = clamp((z + HALF) * .5, 0, 511.99), i = fx | 0, j = fz | 0, a = fx - i, b = fz - j, k = (j * 513 + i) * 4 + c, r = this.rg; return (r[k] * (1 - a) + r[k + 4] * a) * (1 - b) + (r[k + 2052] * (1 - a) + r[k + 2056] * a) * b; }
  /** distance to the nearest driven ground: any track, the camp road or the yard (32 m at most) */
  road(x: number, z: number) { return this.map(x, z, 0) / 8; }
  /** how closed the forest is, 0 to 1 */
  cover(x: number, z: number) { return this.map(x, z, 1) / 255; }
  /** metres to the water's edge, negative in the water (48 m at most) */
  shore(x: number, z: number) { return (this.map(x, z, 2) - 64) / 4; }
  /** farmed ground, 0 to 1 */
  crop(x: number, z: number) { return this.map(x, z, 3) / 255; }
  /** level of the water here, or far below ground where there is none */
  water(x: number, z: number) { if (this.shore(x, z) > 2) return -99; const p = this.j.water; return Math.hypot(x - p.x, z - p.z) < p.r * 1.8 ? p.y : this.j.river.y; }
  /** direction away from the water, for animals that keep dry */
  dry(x: number, z: number): [number, number] { const e = 3, a = this.shore(x + e, z) - this.shore(x - e, z), b = this.shore(x, z + e) - this.shore(x, z - e), l = Math.hypot(a, b) || 1; return [a / l, b / l]; }
  /** nearest point on the loop: [index, distance] */
  trackAt(x: number, z: number): [number, number] { const T = this.j.track; let b = 1e9, k = 0; for (let i = 0; i < T.length; i += 2) { const d = (T[i][0] - x) ** 2 + (T[i][1] - z) ** 2; if (d < b) { b = d; k = i; } } return [k, Math.sqrt(b)]; }
  /** nearest point of any track: where it is and which way the track runs */
  spot(x: number, z: number): { x: number; z: number; h: number; d: number } { let b = 1e9, o = { x, z, h: 0, d: 1e9 }; for (const T of [this.j.track, ...Object.values(this.j.roads)]) for (let i = 0; i < T.length - 1; i++) { const d = (T[i][0] - x) ** 2 + (T[i][1] - z) ** 2; if (d < b) { b = d; o = { x: T[i][0], z: T[i][1], h: Math.atan2(T[i + 1][0] - T[i][0], -(T[i + 1][1] - T[i][1])), d: Math.sqrt(d) }; } } return o; }
  /** fill the instance buffer and draw lists for one camera */
  cull(P: Float32Array, cx: number, cy: number, cz: number) {
    const O = this.inst, L = this.lists, V = this.vis, D = this.lod, I = this.tmpI, F = this.tmpF; let w = 0, li = 0, nv = 0;
    // squares in view, nearest first: near trunks then hide far ones cheaply
    for (let i = 0; i < CN; i++) for (let j = 0; j < CN; j++) { const x = i * CS + CS / 2 - HALF, z = j * CS + CS / 2 - HALF; if (inside(P, x, 6, z, 62)) V[nv++] = Math.max(0, Math.round((Math.hypot(x - cx, z - cz) - 46) * 8)) * 256 + i * CN + j; } const order = V.subarray(0, nv).sort();
    for (const k of this.kinds) { const { a, r, lods, at } = k, d0 = k.d0 * D, d1 = k.d1 * (lods === 3 ? .5 + .5 * D : D), b0 = d0 * .16, b1 = d1 * .08, end = lods === 3 ? 1e9 : d1 + b1; let n0 = 0, n1 = 0, n2 = 0;
      for (let c = 0; c < nv; c++) { const v = order[c], near = Math.floor(v / 256) / 8; if (near > end) break; const q = v % 256; for (let i = at[q], e = at[q + 1]; i < e; i++) { const o = i * 8, x = a[o], y = a[o + 1], z = a[o + 2], s = a[o + 3], dx = x - cx, dy = y - cy, dz = z - cz, d = Math.sqrt(dx * dx + dy * dy * .3 + dz * dz); if (d > end || !inside(P, x, y + k.cy * s, z, r * s + .3)) continue;
        if (d <= d0 + b0 && n0 < MAXI) { I[0][n0] = o; F[0][n0++] = d > d0 ? 1 - (d - d0) / b0 : 1; }
        if (d >= d0 && d <= d1 + b1 && n1 < MAXI) { I[1][n1] = o; F[1][n1++] = d < d0 + b0 ? -(1 - (d - d0) / b0) : d > d1 ? 1 - (d - d1) / b1 : 1; }
        if (lods === 3 && d >= d1 && n2 < MAXI) { I[2][n2] = o; F[2][n2++] = d < d1 + b1 ? -(1 - (d - d1) / b1) : 1; } } }
      for (let lod = 0; lod < lods; lod++) { const st = w, m = Math.min([n0, n1, n2][lod], MAXI - w), J = I[lod], G = F[lod]; for (let i = 0; i < m; i++) { const o = J[i], q = w * 8; O[q] = a[o]; O[q + 1] = a[o + 1]; O[q + 2] = a[o + 2]; O[q + 3] = a[o + 3]; O[q + 4] = a[o + 4]; O[q + 5] = a[o + 5]; O[q + 6] = G[i]; O[q + 7] = a[o + 7]; w++; } const e = L[li] ??= { key: '', lod: 0, off: 0, n: 0 }; e.key = k.key; e.lod = lod; e.off = st * 32; e.n = w - st; li++; } }
    L.length = li; this.instN = w; }
  /** quadtree of 32x32-quad tiles; ranges double per level, vertices morph between levels */
  terrain(P: Float32Array, cx: number, cy: number, cz: number, base: number) { let n = 0; const T = this.tiles; const rec = (x: number, z: number, s: number, l: number) => { const h = s / 2, mx = x + h, mz = z + h; if (!inside(P, mx, 6, mz, h * 1.42 + 14)) return; const dx = Math.max(Math.abs(cx - mx) - h, 0), dz = Math.max(Math.abs(cz - mz) - h, 0), d = Math.hypot(dx, dz); if (l > 0 && d < base * 2 ** (l - 1)) { rec(x, z, h, l - 1); rec(mx, z, h, l - 1); rec(x, mz, h, l - 1); rec(mx, mz, h, l - 1); return; } if (n < 500) { T[n * 4] = x; T[n * 4 + 1] = z; T[n * 4 + 2] = s; T[n * 4 + 3] = l === 4 ? 1e5 : base * 2 ** l; n++; } }; void cy; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) rec(-HALF + i * 256, -HALF + j * 256, 256, 4);
    // near tiles first: hidden ground behind a rise costs nothing
    this.tileN = n; }
  /** 8 m grass cells in three density rings, nearest first */
  grass(P: Float32Array, cx: number, cz: number, R: [number, number, number]) { const B: [number, number, number][][] = [[], [], []]; const r = Math.ceil(R[2] / 8), ci = Math.floor(cx / 8), cj = Math.floor(cz / 8); for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { const x = ci + i, z = cj + j; if (x < -64 || z < -64 || x > 63 || z > 63) continue; const mx = x * 8 + 4, mz = z * 8 + 4, d = Math.hypot(Math.max(Math.abs(mx - cx) - 4, 0), Math.max(Math.abs(mz - cz) - 4, 0)); if (d > R[2]) continue; const y = this.height(mx, mz); if (!inside(P, mx, y + .5, mz, 6.4)) continue; B[d < R[0] ? 0 : d < R[1] ? 1 : 2].push([d, x, z]); }
    B.forEach((b, l) => { b.sort((p, q) => p[0] - q[0]); const m = Math.min(b.length, 512); this.cellN[l] = m; for (let i = 0; i < m; i++) { const o = (l * 8 * 64 + i) * 2; this.cells[o] = b[i][1]; this.cells[o + 1] = b[i][2]; } }); }
}
void smooth;
