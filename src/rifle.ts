// What a bullet meets: the first animal along the line of sight, and where on its body.
import { dot, sub, type V3 } from './math'; import type { Tiger } from './tiger'; import type { Beast } from './beast'; import type { Wild } from './wild'; import type { World } from './world'; import type { View } from './renderer'; import { clear, speciesOf } from './photo';
export interface Hit { b: Beast | null; kind: string; where: 'head' | 'chest' | 'hip'; d: number }
export const NEVER = ['tigress', 'leopard', 'elephant', 'rhino', 'bear', 'vulture', 'mugger', 'peafowl', 'macaque'];
export function aim(v: View, cat: Tiger, wild: Wild, w: World, wide = 0): Hit | null {
  const f: V3 = [-v.b[0], -v.b[1], -v.b[2]]; let best: Hit | null = null; const test = (b: Beast | null, kind: string, M: V3[], h: number) => M.forEach((m, i) => { const d = sub(m, v.p), t = dot(d, f); if (t < 2 || t > 320 || (best && t > best.d)) return; const o = Math.hypot(d[0] - f[0] * t, d[1] - f[1] * t, d[2] - f[2] * t), r = (i ? Math.max(.2, .185 * h) : Math.max(.11, .095 * h)) + wide; if (o < r && clear(w, v.p, m)) best = { b, kind, where: i === 0 ? 'head' : i === 1 ? 'chest' : 'hip', d: t }; });
  test(null, 'tigress', cat.marks(), 1); for (const b of wild.all) if (b.ready && !b.dead && b.d < 330) test(b, speciesOf(b.kind), b.marks(), b.k.h * b.sc); return best;
}
