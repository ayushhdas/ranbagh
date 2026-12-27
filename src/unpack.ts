// A few background threads for unpacking, so the game never stops while something loads. They close again when there is nothing left to do.
import type { Pixels } from './unpack.worker';
interface Job { m: object; t: Transferable[]; ok: (v: never) => void; no: (e: Error) => void }
const N = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1)), Q: Job[] = [], free: Worker[] = []; let live = 0, timer = 0;
const at = new URL('./c/', document.baseURI).href;
function next() {
  while (Q.length) {
    let w = free.pop(); if (!w) { if (live >= N) return; live++; w = new Worker(new URL('./unpack.worker.ts', import.meta.url), { type: 'module' }); } const W = w, j = Q.shift()!;
    W.onmessage = (e: MessageEvent<{ out?: never; err?: string }>) => { free.push(W); if (e.data.err) j.no(new Error(e.data.err)); else j.ok(e.data.out!); next(); };
    W.onerror = e => { live--; W.terminate(); j.no(new Error(`unpacking thread: ${e.message || 'could not start'}`)); next(); }; W.postMessage(j.m, j.t);
  }
  clearTimeout(timer); timer = window.setTimeout(() => { if (Q.length) return; for (const w of free.splice(0)) { w.terminate(); live--; } }, 4000);
}
const ask = <T>(buf: ArrayBuffer, rgba: boolean, drop: number) => new Promise<T>((ok, no) => { Q.push({ m: { buf, at, rgba, drop }, t: [buf], ok: ok as never, no }); next(); });
export const isPacked = (b: ArrayBuffer) => b.byteLength > 20 && new DataView(b).getUint32(0, true) === 0x315a4252;
export const unpack = (b: ArrayBuffer) => ask<ArrayBuffer>(b, false, 0);
export const pixels = (b: ArrayBuffer, drop: number) => ask<Pixels>(b, true, drop);
