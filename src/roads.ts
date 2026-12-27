// The tracks as a network: shortest way from anywhere to anywhere, for the line on the map and for people trying to get away.
import type { WorldJson } from './world';
export type P2 = [number, number];
export class Roads {
  /** junction-dense points about 6 m apart */ n: P2[] = []; e: [number, number][][] = []; /** nodes of each named track, in order */ line: { name: string; id: number[] }[] = [];
  private from!: Int32Array; private cost!: Float32Array; private seen!: Uint8Array;
  constructor(j: WorldJson) {
    const lay = (name: string, pts: P2[], loop: boolean) => {
      const id: number[] = []; let last: P2 | null = null; pts.forEach((p, i) => { if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) < 6 && i < pts.length - 1) return; id.push(this.n.length); this.n.push([p[0], p[1]]); this.e.push([]); last = p; });
      for (let i = 1; i < id.length; i++) this.link(id[i - 1], id[i]); if (loop) this.link(id[id.length - 1], id[0]); this.line.push({ name, id });
    };
    lay('loop', j.track, true); for (const k in j.roads) lay(k, j.roads[k], false); lay('camp', j.camp.spur, false);
    // where two tracks touch, one can turn from one into the other
    for (let a = 0; a < this.line.length; a++) for (const i of this.line[a].id) for (let b = 0; b < a; b++) { let k = -1, d = 7.5; for (const q of this.line[b].id) { const l = Math.hypot(this.n[i][0] - this.n[q][0], this.n[i][1] - this.n[q][1]); if (l < d) { d = l; k = q; } } if (k >= 0) this.link(i, k); }
    // the ends of a track always reach the nearest other one
    for (let a = 1; a < this.line.length; a++) { const L = this.line[a].id; for (const i of [L[0], L[L.length - 1]]) { let k = -1, d = 26; this.line.forEach((o, b) => { if (b !== a) for (const q of o.id) { const l = Math.hypot(this.n[i][0] - this.n[q][0], this.n[i][1] - this.n[q][1]); if (l < d) { d = l; k = q; } } }); if (k >= 0) this.link(i, k); } }
    const N = this.n.length; this.from = new Int32Array(N); this.cost = new Float32Array(N); this.seen = new Uint8Array(N);
  }
  private link(a: number, b: number) { if (a === b || this.e[a].some(q => q[0] === b)) return; const d = Math.max(.1, Math.hypot(this.n[a][0] - this.n[b][0], this.n[a][1] - this.n[b][1])); this.e[a].push([b, d]); this.e[b].push([a, d]); }
  near(x: number, z: number): number { let k = 0, b = 1e12; for (let i = 0; i < this.n.length; i++) { const d = (this.n[i][0] - x) ** 2 + (this.n[i][1] - z) ** 2; if (d < b) { b = d; k = i; } } return k; }
  /** node list from a to b; `away` makes ground near a point expensive, so a fugitive does not ride back into the jeep */
  path(a: number, b: number, away?: { x: number; z: number; r: number }): number[] {
    const N = this.n.length, C = this.cost, F = this.from, S = this.seen; C.fill(1e9); S.fill(0); C[a] = 0; F[a] = -1; const heap: [number, number][] = [[0, a]]; const G = this.n[b];
    while (heap.length) { let m = 0; for (let i = 1; i < heap.length; i++) if (heap[i][0] < heap[m][0]) m = i; const [, i] = heap[m]; heap[m] = heap[heap.length - 1]; heap.pop(); if (S[i]) continue; S[i] = 1; if (i === b) break; for (const [q, d] of this.e[i]) { if (S[q]) continue; const p = this.n[q]; let c = C[i] + d; if (away) { const l = Math.hypot(p[0] - away.x, p[1] - away.z); if (l < away.r) c += d * 14 * (1 - l / away.r); } if (c < C[q]) { C[q] = c; F[q] = i; heap.push([c + Math.hypot(p[0] - G[0], p[1] - G[1]), q]); } } }
    if (a !== b && !S[b]) return []; const o: number[] = []; for (let i = b; i >= 0 && o.length <= N; i = F[i]) o.push(i); return o.reverse();
  }
  len(p: number[]) { let l = 0; for (let i = 1; i < p.length; i++) l += Math.hypot(this.n[p[i]][0] - this.n[p[i - 1]][0], this.n[p[i]][1] - this.n[p[i - 1]][1]); return l; }
}
