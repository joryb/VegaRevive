// Included after ggml's vecdotq.cuh in the pinned MMVQ translation unit.
#pragma once

#if defined(__gfx900__) || defined(__gfx902__)
static __device__ __forceinline__ uint32_t vr_mxfp4_half_high_bytes(uint32_t nibbles) {
    // E2M1 magnitudes as binary16 high bytes. Their low bytes are all zero.
    const uint32_t indices = nibbles & 0x07070707u;
    const uint32_t magnitude = __builtin_amdgcn_perm(0x4a484644u, 0x42403c00u, indices);
    return magnitude | ((nibbles & 0x08080808u) << 4);
}

static __device__ __forceinline__ half2 vr_mxfp4_half_pair(uint32_t packed_bits) {
    static_assert(sizeof(half2) == sizeof(uint32_t));
    half2 result;
    __builtin_memcpy(&result, &packed_bits, sizeof(result));
    return result;
}

static __device__ __forceinline__ float vr_mxfp4_dot4(uint32_t weights, uint32_t q8) {
    const half2 w01 = vr_mxfp4_half_pair(__builtin_amdgcn_perm(weights, 0u, 0x05000400u));
    const half2 w23 = vr_mxfp4_half_pair(__builtin_amdgcn_perm(weights, 0u, 0x07000600u));
    uint32_t packed01, packed23;
    // Convert signed bytes directly into the two halfwords. The generic
    // intrinsic lowered to an intermediate FP32 conversion for each byte.
    asm("v_cvt_f16_i16_sdwa %0, sext(%2) dst_sel:WORD_0 dst_unused:UNUSED_PAD src0_sel:BYTE_0\n"
        "v_cvt_f16_i16_sdwa %0, sext(%2) dst_sel:WORD_1 dst_unused:UNUSED_PRESERVE src0_sel:BYTE_1\n"
        "v_cvt_f16_i16_sdwa %1, sext(%2) dst_sel:WORD_0 dst_unused:UNUSED_PAD src0_sel:BYTE_2\n"
        "v_cvt_f16_i16_sdwa %1, sext(%2) dst_sel:WORD_1 dst_unused:UNUSED_PRESERVE src0_sel:BYTE_3"
        : "=&v"(packed01), "=&v"(packed23) : "v"(q8));
    const half2 a01 = vr_mxfp4_half_pair(packed01);
    const half2 a23 = vr_mxfp4_half_pair(packed23);
    // Each product is an integer of magnitude <= 1536. A two-product sum
    // above 2048 is necessarily even: an odd factor has magnitude <= 3.
    // Binary16 therefore represents both partials exactly; widen before adding.
    const float2 sums = __half22float2(__hfma2(w23, a23, __hmul2(w01, a01)));
    return sums.x + sums.y;
}
#endif

static __device__ __forceinline__ float vr_vec_dot_mxfp4_q8_1(
    const void * __restrict__ vbq, const block_q8_1 * __restrict__ bq8_1,
    const int & kbx, const int & iqs) {
#if defined(__gfx900__) || defined(__gfx902__)
    const block_mxfp4 * bq4 = static_cast<const block_mxfp4 *>(vbq) + kbx;
    const int * q8 = reinterpret_cast<const int *>(bq8_1->qs) + iqs;
    // At most 32 * 1536 in a block, so the widened sum stays exact in FP32.
    float sum = 0.0f;
#pragma unroll
    for (int l = 0; l < VDR_MXFP4_Q8_1_MMVQ; ++l) {
        const uint32_t packed = get_int_b1(bq4->qs, iqs + l);
        sum += vr_mxfp4_dot4(vr_mxfp4_half_high_bytes(packed), q8[l]);
        sum += vr_mxfp4_dot4(vr_mxfp4_half_high_bytes(packed >> 4), q8[l + 4]);
    }
    const float scale = ggml_cuda_e8m0_to_fp32(bq4->e) * 0.5f * __low2float(bq8_1->ds);
    return scale * sum;
#else
    return vec_dot_mxfp4_q8_1(vbq, bq8_1, kbx, iqs);
#endif
}
