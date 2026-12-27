// ASTC texture decoder for browsers whose graphics chip cannot read ASTC. Arm astc-encoder 5.3.0 (Apache 2.0), decoder part only.
#include "astcenc.h"
#include <cstdlib>
#include <cstdint>
static astcenc_context *C; static unsigned cx, cy;
extern "C" {
__attribute__((export_name("get"))) void *get(unsigned n) { return malloc(n); }
__attribute__((export_name("put"))) void put(void *p) { free(p); }
// one layer of one mip level to RGBA8. Values come out as stored: the texture's own colour space is applied by WebGL
__attribute__((export_name("decode"))) int decode(const uint8_t *src, unsigned n, unsigned w, unsigned h, unsigned bx, unsigned by, uint8_t *dst) {
  if (!C || cx != bx || cy != by) { if (C) astcenc_context_free(C); C = nullptr; astcenc_config g; int e = astcenc_config_init(ASTCENC_PRF_LDR, bx, by, 1, ASTCENC_PRE_FASTEST, ASTCENC_FLG_DECOMPRESS_ONLY, &g); if (e) return e; e = astcenc_context_alloc(&g, 1, &C); if (e) return e; cx = bx; cy = by; }
  void *s[1] = {dst}; astcenc_image im{w, h, 1, ASTCENC_TYPE_U8, s}; const astcenc_swizzle z{ASTCENC_SWZ_R, ASTCENC_SWZ_G, ASTCENC_SWZ_B, ASTCENC_SWZ_A}; int e = astcenc_decompress_image(C, src, n, &im, &z, 0); astcenc_decompress_reset(C); return e;
}
}
