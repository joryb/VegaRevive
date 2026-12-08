// Independently expressed E2M1 integer expansion. Values are doubled; scaling
// and the matrix-vector dispatcher are deliberately outside this primitive.
// C99/OpenCL C and C++ share this implementation so the CPU harness exercises
// the arithmetic compiled for gfx900, including unsigned 32-bit wraparound.
#ifndef VEGA_MXFP4_UNPACK_H
#define VEGA_MXFP4_UNPACK_H
#if defined(__OPENCL_C_VERSION__)
#define VEGA_PERM(a, b, s) __builtin_amdgcn_perm((a), (b), (s))
#else
#include <stdint.h>
static inline uint32_t vega_perm(uint32_t a, uint32_t b, uint32_t selectors) {
    uint32_t out = 0;
    for (unsigned lane = 0; lane < 4; ++lane) {
        unsigned selector = (selectors >> (8 * lane)) & 255;
        // Callers use selectors 0..7; other hardware selector semantics are
        // outside this harness and are not silently emulated.
        if (selector > 7) return 0;
        uint32_t word = selector < 4 ? b : a;
        out |= ((word >> (8 * (selector & 3))) & 255) << (8 * lane);
    }
    return out;
}
#define VEGA_PERM(a, b, s) vega_perm((a), (b), (s))
#endif
static inline unsigned vega_mxfp4_table(unsigned q) {
    unsigned lo = VEGA_PERM(0x0c080604U, 0x03020100U, q & 0x07070707U);
    unsigned hi = VEGA_PERM(0xf4f8fafcU, 0xfdfeff00U, q & 0x07070707U);
    return VEGA_PERM(hi, lo, 0x03020100U | ((q & 0x08080808U) >> 1));
}
static inline unsigned vega_mxfp4_signed_magnitude(unsigned q) {
    unsigned magnitude = VEGA_PERM(0x0c080604U, 0x03020100U, q & 0x07070707U);
    unsigned signs = (q & 0x08080808U) >> 3;
    unsigned high = (q & 0x08080808U) << 4;
    // high-signs yields 0x00 or 0x7f per byte, without inter-byte borrow.
    // The following addition cannot carry: each intermediate byte <= 128.
    // Final XOR produces two's complement, including negative zero -> zero.
    return ((magnitude ^ (high - signs)) + signs) ^ high;
}
#undef VEGA_PERM
#endif
