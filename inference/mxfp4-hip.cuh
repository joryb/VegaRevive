// Included after ggml's vecdotq.cuh in the pinned MMVQ translation unit.
#pragma once

#if defined(__gfx900__) || defined(__gfx902__)
static __device__ __forceinline__ uint32_t vr_mxfp4_half_high_bytes(uint32_t nibbles) {
    // E2M1 magnitudes as binary16 high bytes. Their low bytes are all zero.
    const uint32_t indices = nibbles & 0x07070707u;
    const uint32_t positive = __builtin_amdgcn_perm(0x4a484644u, 0x42403c00u, indices);
    const uint32_t negative = __builtin_amdgcn_perm(0xcac8c6c4u, 0xc2c0bc00u, indices);
    const uint32_t select = 0x03020100u | ((nibbles & 0x08080808u) >> 1);
    return __builtin_amdgcn_perm(negative, positive, select);
}

static __device__ __forceinline__ half2 vr_mxfp4_half_pair(uint32_t packed_bits) {
    static_assert(sizeof(half2) == sizeof(uint32_t));
    half2 result;
    __builtin_memcpy(&result, &packed_bits, sizeof(result));
    return result;
}

template <unsigned shift>
static __device__ __forceinline__ int vr_mxfp4_signed_byte(uint32_t packed) {
    return int(((packed >> shift) & 0xffu) ^ 0x80u) - 128;
}

static __device__ __forceinline__ int vr_mxfp4_dot4(uint32_t weights, uint32_t q8) {
    const half2 w01 = vr_mxfp4_half_pair(__builtin_amdgcn_perm(weights, 0u, 0x05000400u));
    const half2 w23 = vr_mxfp4_half_pair(__builtin_amdgcn_perm(weights, 0u, 0x07000600u));
    const half2 a01 = __halves2half2(__int2half_rn(vr_mxfp4_signed_byte<0>(q8)),
                                    __int2half_rn(vr_mxfp4_signed_byte<8>(q8)));
    const half2 a23 = __halves2half2(__int2half_rn(vr_mxfp4_signed_byte<16>(q8)),
                                    __int2half_rn(vr_mxfp4_signed_byte<24>(q8)));
    // Each product is an integer of magnitude <= 1536. A two-product sum
    // above 2048 is necessarily even: an odd factor has magnitude <= 3.
    // Binary16 therefore represents both partials exactly; widen before adding.
    const float2 sums = __half22float2(__hfma2(w23, a23, __hmul2(w01, a01)));
    return int(sums.x + sums.y);
}
#endif

static __device__ __forceinline__ float vr_vec_dot_mxfp4_q8_1(
    const void * __restrict__ vbq, const block_q8_1 * __restrict__ bq8_1,
    const int & kbx, const int & iqs) {
#if defined(__gfx900__) || defined(__gfx902__)
    const block_mxfp4 * bq4 = static_cast<const block_mxfp4 *>(vbq) + kbx;
    const int * q8 = reinterpret_cast<const int *>(bq8_1->qs) + iqs;
    int sum = 0;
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
