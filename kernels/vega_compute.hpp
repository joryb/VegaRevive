// Native gfx900 primitives. FP16 operands accumulate in FP32; no matrix cores.
#pragma once
#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include <cmath>
#include <cstdint>

namespace vega {
template<class T> __device__ float fp32(T value) { return float(value); }
template<> __device__ inline float fp32(__half value) { return __half2float(value); }

// 16x16 LDS tiles, including non-multiple dimensions. Both inputs row-major.
template<class T> __global__ void gemm(const T* a, const T* b, float* c, int m, int n, int k) {
    __shared__ float as[16][16], bs[16][16];
    int row = blockIdx.y * 16 + threadIdx.y, col = blockIdx.x * 16 + threadIdx.x;
    float sum = 0;
    for (int start = 0; start < k; start += 16) {
        int ak = start + threadIdx.x, bk = start + threadIdx.y;
        as[threadIdx.y][threadIdx.x] = row < m && ak < k ? fp32(a[row*k+ak]) : 0;
        bs[threadIdx.y][threadIdx.x] = bk < k && col < n ? fp32(b[bk*n+col]) : 0;
        __syncthreads();
        for (int j = 0; j < 16; ++j) sum += as[threadIdx.y][j] * bs[j][threadIdx.x];
        __syncthreads();
    }
    if (row < m && col < n) c[row*n+col] = sum;
}

__global__ void dequant_i8(const int8_t* weights, const float* scales, float* out, int rows, int cols) {
    unsigned i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < unsigned(rows*cols)) out[i] = float(weights[i]) * scales[i / cols];
}

__global__ void silu(const float* x, float* y, int count) {
    unsigned i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < unsigned(count)) y[i] = x[i] / (1.0f + expf(-x[i]));
}

// Exactly one wave64 block per row; finite input is a caller precondition.
// Stable softmax and RMS normalization use FP32 reductions in LDS.
template<bool Softmax> __global__ void row_reduce(const float* x, float* out, int cols, float eps) {
    __shared__ float scratch[64];
    int lane = threadIdx.x, base = blockIdx.x * cols;
    float value = Softmax ? -INFINITY : 0.0f;
    for (int j = lane; j < cols; j += 64)
        value = Softmax ? fmaxf(value, x[base+j]) : value + x[base+j]*x[base+j];
    scratch[lane] = value; __syncthreads();
    for (int step = 32; step; step /= 2) {
        if (lane < step) scratch[lane] = Softmax ? fmaxf(scratch[lane], scratch[lane+step]) : scratch[lane]+scratch[lane+step];
        __syncthreads();
    }
    float statistic = scratch[0];
    if (Softmax) {
        value = 0;
        for (int j = lane; j < cols; j += 64) value += expf(x[base+j]-statistic);
        __syncthreads(); scratch[lane] = value; __syncthreads();
        for (int step = 32; step; step /= 2) {
            if (lane < step) scratch[lane] += scratch[lane+step];
            __syncthreads();
        }
        float denominator = scratch[0];
        for (int j = lane; j < cols; j += 64) out[base+j] = expf(x[base+j]-statistic)/denominator;
    } else {
        float scale = rsqrtf(statistic / cols + eps);
        for (int j = lane; j < cols; j += 64) out[base+j] = x[base+j] * scale;
    }
}
} // namespace vega
