// LZMA unpacker for the browser. The decoder itself is Igor Pavlov's LzmaDec.c (public domain).
#include "LzmaDec.h"
extern unsigned char __heap_base;
static unsigned short probs[1984 + (768 << 4) + 64];
static void *get(ISzAllocPtr p, size_t n) { return n <= sizeof probs ? probs : 0; }
static void put(ISzAllocPtr p, void *a) {}
static const ISzAlloc A = { get, put };
__attribute__((export_name("base"))) unsigned base(void) { return ((unsigned)&__heap_base + 63) & ~63u; }
// props: 5 bytes, then the stream. Returns the number of bytes written, or a negative error
__attribute__((export_name("unpack"))) int unpack(const Byte *src, unsigned n, Byte *dst, unsigned size) {
  SizeT out = size, in = n - 5; ELzmaStatus st; SRes r = LzmaDecode(dst, &out, src + 5, &in, src, 5, LZMA_FINISH_ANY, &st, &A);
  return r != SZ_OK ? -r - 1 : (int)out;
}
// undo the byte reordering of tools/squeeze.py: kind 1 = planes of `s` with differences, 2 = 16-bit grid `s` wide predicted from left, above and corner
__attribute__((export_name("restore"))) void restore(const Byte *a, Byte *o, unsigned n, unsigned kind, unsigned s) {
  if (kind == 1) { unsigned m = n / s, i, k; for (k = 0; k < s; k++) { Byte v = 0; const Byte *p = a + k * m; for (i = 0; i < m; i++) { v += p[i]; o[i * s + k] = v; } } for (i = m * s; i < n; i++) o[i] = a[i]; }
  else { unsigned m = n / 2, i; unsigned short *q = (unsigned short *)o; for (i = 0; i < m; i++) { unsigned short l = i % s ? q[i - 1] : 0, u = i >= s ? q[i - s] : 0, c = i % s && i >= s ? q[i - s - 1] : 0; q[i] = (unsigned short)(a[i] | a[m + i] << 8) + l + u - c; } }
}
