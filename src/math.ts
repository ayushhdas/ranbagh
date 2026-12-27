// Small column-major matrix and quaternion helpers.
export type V3 = [number, number, number]; export type M4 = Float32Array; export type Q4 = [number, number, number, number];
export const clamp = (v: number, a = 0, b = 1) => v < a ? a : v > b ? b : v;
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const damp = (a: number, b: number, k: number, dt: number) => b + (a - b) * Math.exp(-k * dt);
export const wrap = (a: number) => { a %= 2 * Math.PI; return a > Math.PI ? a - 2 * Math.PI : a < -Math.PI ? a + 2 * Math.PI : a; };
export const m4 = () => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; };
export function mul(o: M4, a: M4, b: M4) { for (let c = 0; c < 4; c++) { const x = b[c * 4], y = b[c * 4 + 1], z = b[c * 4 + 2], w = b[c * 4 + 3]; for (let r = 0; r < 4; r++) T[c * 4 + r] = a[r] * x + a[4 + r] * y + a[8 + r] * z + a[12 + r] * w; } o.set(T); return o; }
const T = new Float32Array(16);
export function perspective(o: M4, fy: number, asp: number, n: number, f: number) { const t = 1 / Math.tan(fy / 2); o.fill(0); o[0] = t / asp; o[5] = t; o[10] = (f + n) / (n - f); o[11] = -1; o[14] = 2 * f * n / (n - f); return o; }
export function ortho(o: M4, hx: number, hy: number, n: number, f: number) { o.fill(0); o[0] = 1 / hx; o[5] = 1 / hy; o[10] = 2 / (n - f); o[14] = (f + n) / (n - f); o[15] = 1; return o; }
/** view matrix from position and an orthonormal right / up / back basis */
export function viewOf(o: M4, p: V3, r: V3, u: V3, b: V3) { o[0] = r[0]; o[4] = r[1]; o[8] = r[2]; o[1] = u[0]; o[5] = u[1]; o[9] = u[2]; o[2] = b[0]; o[6] = b[1]; o[10] = b[2]; o[3] = o[7] = o[11] = 0; o[15] = 1; o[12] = -(r[0] * p[0] + r[1] * p[1] + r[2] * p[2]); o[13] = -(u[0] * p[0] + u[1] * p[1] + u[2] * p[2]); o[14] = -(b[0] * p[0] + b[1] * p[1] + b[2] * p[2]); return o; }
export function invert(o: M4, m: M4) {
  const [a, b, c, d, e, f, g, h, i, j, k, l, n, p, q, r] = m; const A = a * f - b * e, B = a * g - c * e, C = a * h - d * e, D = b * g - c * f, E = b * h - d * f, F = c * h - d * g, G = i * p - j * n, H = i * q - k * n, I = i * r - l * n, J = j * q - k * p, K = j * r - l * p, L = k * r - l * q; let t = A * L - B * K + C * J + D * I - E * H + F * G; t = 1 / t;
  o[0] = (f * L - g * K + h * J) * t; o[1] = (c * K - b * L - d * J) * t; o[2] = (p * F - q * E + r * D) * t; o[3] = (k * E - j * F - l * D) * t; o[4] = (g * I - e * L - h * H) * t; o[5] = (a * L - c * I + d * H) * t; o[6] = (q * C - n * F - r * B) * t; o[7] = (i * F - k * C + l * B) * t; o[8] = (e * K - f * I + h * G) * t; o[9] = (b * I - a * K - d * G) * t; o[10] = (n * E - p * C + r * A) * t; o[11] = (j * C - i * E - l * A) * t; o[12] = (f * H - e * J - g * G) * t; o[13] = (a * J - b * H + c * G) * t; o[14] = (p * B - n * D - q * A) * t; o[15] = (i * D - j * B + k * A) * t; return o;
}
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mulS = (a: V3, s: number): V3 => [a[0] * s, a[1] * s, a[2] * s], dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = (a: V3) => Math.hypot(a[0], a[1], a[2]), norm = (a: V3): V3 => mulS(a, 1 / (len(a) || 1));
export const qmul = (a: Q4, b: Q4): Q4 => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export const qrot = (q: Q4, v: V3): V3 => { const t = mulS(cross([q[0], q[1], q[2]], v), 2); return add(add(v, mulS(t, q[3])), cross([q[0], q[1], q[2]], t)); };
export const qaxis = (x: number, y: number, z: number, a: number): Q4 => { const s = Math.sin(a / 2); return [x * s, y * s, z * s, Math.cos(a / 2)]; };
export const qnorm = (q: Q4): Q4 => { const l = Math.hypot(...q) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l]; };
export function compose(o: M4, p: V3, q: Q4, s = 1) { const [x, y, z, w] = q; o[0] = (1 - 2 * (y * y + z * z)) * s; o[1] = 2 * (x * y + z * w) * s; o[2] = 2 * (x * z - y * w) * s; o[3] = 0; o[4] = 2 * (x * y - z * w) * s; o[5] = (1 - 2 * (x * x + z * z)) * s; o[6] = 2 * (y * z + x * w) * s; o[7] = 0; o[8] = 2 * (x * z + y * w) * s; o[9] = 2 * (y * z - x * w) * s; o[10] = (1 - 2 * (x * x + y * y)) * s; o[11] = 0; o[12] = p[0]; o[13] = p[1]; o[14] = p[2]; o[15] = 1; return o; }
export function planes(m: M4, o: Float32Array) { for (let i = 0; i < 6; i++) { const r = i >> 1, s = i & 1 ? -1 : 1, a = m[3] + s * m[r], b = m[7] + s * m[4 + r], c = m[11] + s * m[8 + r], d = m[15] + s * m[12 + r], l = 1 / Math.hypot(a, b, c); o[i * 4] = a * l; o[i * 4 + 1] = b * l; o[i * 4 + 2] = c * l; o[i * 4 + 3] = d * l; } }
export const inside = (p: Float32Array, x: number, y: number, z: number, r: number) => { for (let i = 0; i < 24; i += 4) if (p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3] < -r) return false; return true; };
