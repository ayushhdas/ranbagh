#!/bin/bash
# Builds public/c/lz.wasm and astc.wasm. Needs zig (pip download ziglang), LzmaDec.c/.h (github.com/ip7z/7zip/C) and astc-encoder 5.3.0
set -e; Z=${ZIG:-/var/tmp/zig/x/ziglang/zig}; L=${LZ:-/var/tmp/r/lz}; A=${ASTC:-/var/tmp/r/astc-encoder-5.3.0/Source}; cd "$(dirname "$0")"; O=../../public/c; mkdir -p $O; export ZIG_GLOBAL_CACHE_DIR=/var/tmp/zig/cache ZIG_LOCAL_CACHE_DIR=/var/tmp/zig/cache
$Z cc -target wasm32-wasi -mexec-model=reactor -O3 -DZ7_ST -DNDEBUG -I$L lz.c $L/LzmaDec.c -Wl,--strip-all,-z,stack-size=65536 -o $O/lz.wasm
S=""; for f in block_sizes color_quantize color_unquantize decompress_symbolic diagnostic_trace entry image integer_sequence mathlib mathlib_softfloat partition_tables percentile_tables quantization symbolic_physical weight_quant_xfer_tables; do S="$S $A/astcenc_$f.cpp"; done
$Z c++ -target wasm32-wasi -mexec-model=reactor -O3 -std=c++17 -fno-exceptions -fno-rtti -DNDEBUG -DASTCENC_DECOMPRESS_ONLY -DASTCENC_BLOCK_MAX_TEXELS=64 -DASTCENC_SVE=0 -DASTCENC_SSE=0 -DASTCENC_AVX=0 -DASTCENC_NEON=0 -DASTCENC_POPCNT=0 -DASTCENC_F16C=0 -include onethread.h -I$A astc.cpp $S -Wl,--strip-all -o $O/astc.wasm
ls -l $O
