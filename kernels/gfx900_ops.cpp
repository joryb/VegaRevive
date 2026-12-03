// Bounded native Vega 10 microkernels for compile inspection and on-card correctness.
#include <hip/hip_fp16.h>
#include <hip/hip_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>

__global__ void packed_half_add(const __half2* a, const __half2* b, __half2* c) {
    const unsigned i = threadIdx.x;
    c[i] = __hadd2(a[i], b[i]);
}

// Two unsigned nibbles per byte, zero point 8, and one scale per 16 values.
__global__ void unpack_q4(const uint8_t* packed, const float* scale, float* values) {
    const unsigned i = threadIdx.x;
    const unsigned word = packed[i >> 1];
    const int q = int((word >> ((i & 1) * 4)) & 15);
    values[i] = float(q - 8) * scale[i >> 4];
}

static void check(hipError_t status) {
    if (status != hipSuccess) {
        std::fprintf(stderr, "%s\n", hipGetErrorString(status));
        std::exit(1);
    }
}

int main(int argc, char** argv) {
    if (argc != 3 || std::getenv("HSA_OVERRIDE_GFX_VERSION")) return 2;
    char* end;
    long index = std::strtol(argv[1], &end, 10);
    if (end == argv[1] || *end || index < 0 || index > 1024) return 2;
    hipDeviceProp_t properties{};
    int count = 0;
    if (hipGetDeviceCount(&count) != hipSuccess || index >= count) return 2;
    check(hipGetDeviceProperties(&properties, static_cast<int>(index)));
    if (std::strncmp(properties.gcnArchName, "gfx900", 6) ||
        (properties.gcnArchName[6] && properties.gcnArchName[6] != ':')) return 2;
    char bdf[32]{};
    check(hipDeviceGetPCIBusId(bdf, sizeof(bdf), static_cast<int>(index)));
    if (std::strcmp(bdf, argv[2])) return 2;
    check(hipSetDevice(static_cast<int>(index)));

    __half2 a[64], b[64], c[64];
    for (int i = 0; i < 64; ++i) {
        a[i] = __floats2half2_rn(float(i) * 0.5f, float(i) * -0.5f);
        b[i] = __floats2half2_rn(1.0f, 0.5f);
    }
    __half2 *da, *db, *dc;
    check(hipMalloc(&da, sizeof(a)));
    check(hipMalloc(&db, sizeof(b)));
    check(hipMalloc(&dc, sizeof(c)));
    check(hipMemcpy(da, a, sizeof(a), hipMemcpyHostToDevice));
    check(hipMemcpy(db, b, sizeof(b), hipMemcpyHostToDevice));
    hipLaunchKernelGGL(packed_half_add, dim3(1), dim3(64), 0, 0, da, db, dc);
    check(hipGetLastError());
    check(hipMemcpy(c, dc, sizeof(c), hipMemcpyDeviceToHost));
    check(hipFree(da));
    check(hipFree(db));
    check(hipFree(dc));
    for (int i = 0; i < 64; ++i) {
        if (__low2float(c[i]) != i * 0.5f + 1.0f || __high2float(c[i]) != i * -0.5f + 0.5f) return 1;
    }

    uint8_t packed[32];
    for (unsigned i = 0; i < 32; ++i) packed[i] = static_cast<uint8_t>(i * 17u + 19u);
    float scales[] = {0.25f, 0.5f, 1.0f, 2.0f}, observed[64];
    uint8_t* dp;
    float *ds, *dv;
    check(hipMalloc(&dp, sizeof(packed)));
    check(hipMalloc(&ds, sizeof(scales)));
    check(hipMalloc(&dv, sizeof(observed)));
    check(hipMemcpy(dp, packed, sizeof(packed), hipMemcpyHostToDevice));
    check(hipMemcpy(ds, scales, sizeof(scales), hipMemcpyHostToDevice));
    hipLaunchKernelGGL(unpack_q4, dim3(1), dim3(64), 0, 0, dp, ds, dv);
    check(hipGetLastError());
    check(hipMemcpy(observed, dv, sizeof(observed), hipMemcpyDeviceToHost));
    check(hipFree(dp));
    check(hipFree(ds));
    check(hipFree(dv));
    for (unsigned i = 0; i < 64; ++i) {
        const int q = i % 2 ? packed[i / 2] / 16 : packed[i / 2] % 16;
        if (observed[i] != (q - 8) * scales[i / 16]) return 1;
    }
    std::printf("{\"status\":\"PASS\",\"architecture\":\"gfx900\",\"bdf\":\"%s\","
                "\"fp16_values\":128,\"q4_values\":64}\n", bdf);
}
