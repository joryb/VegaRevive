// One bounded gfx900 dispatch. Compare every lane with an exact CPU reference.
#include <hip/hip_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#define HIP(call) do { hipError_t rc = (call); if (rc != hipSuccess) { \
  fprintf(stderr, "%s: %s\n", #call, hipGetErrorString(rc)); return 1; } } while (0)

#ifndef EXPECTED_CUS
#define EXPECTED_CUS 60
#endif
static_assert(EXPECTED_CUS == 60 || EXPECTED_CUS == 64, "Unsupported trial");

struct Sample { unsigned hw, value; float fp; };
constexpr unsigned N = 4096 * 64;

__global__ void probe(Sample *out, unsigned seed) {
    unsigned i = blockIdx.x * blockDim.x + threadIdx.x;
    unsigned hw;
    asm volatile("s_getreg_b32 %0, hwreg(HW_REG_HW_ID)" : "=s"(hw));
    unsigned x = i ^ seed;
    float sum = 0;
    for (int k = 0; k < 16; ++k) {
        x = 1664525u * x + 1013904223u;
        sum += float(int(x & 255) - 128) * float(int((x >> 16) & 255) - 128);
    }
    out[i] = {hw, x, sum};
}

int main() {
    if (getenv("HSA_OVERRIDE_GFX_VERSION")) return 1;
    int device;
    HIP(hipDeviceGetByPCIBusId(&device, "0000:03:00.0"));
    hipDeviceProp_t prop{};
    HIP(hipGetDeviceProperties(&prop, device));
    char address[32]{};
    HIP(hipDeviceGetPCIBusId(address, sizeof(address), device));
    if (strcmp(address, "0000:03:00.0") || strncmp(prop.gcnArchName, "gfx900", 6) ||
        prop.multiProcessorCount != EXPECTED_CUS || prop.warpSize != 64) {
        fprintf(stderr, "%s %s %d CUs\n", address, prop.gcnArchName, prop.multiProcessorCount);
        return 1;
    }
    HIP(hipSetDevice(device));
    Sample *gpu;
    std::vector<Sample> host(N);
    HIP(hipMalloc(&gpu, N * sizeof(Sample)));
    constexpr unsigned seed = 0xa51407b3;
    probe<<<N / 64, 64>>>(gpu, seed);
    HIP(hipGetLastError());
    HIP(hipMemcpy(host.data(), gpu, N * sizeof(Sample), hipMemcpyDeviceToHost));
    HIP(hipFree(gpu));
    unsigned counts[4][16]{}, errors = 0;
    for (unsigned i = 0; i < N; ++i) {
        const Sample &s = host[i];
        unsigned se = (s.hw >> 13) & 3, cu = (s.hw >> 8) & 15;
        ++counts[se][cu];
        unsigned x = i ^ seed;
        int sum = 0;
        for (int k = 0; k < 16; ++k) {
            x = unsigned(1664525ULL * x + 1013904223ULL);
            sum += (int(x % 256) - 128) * (int((x / 65536) % 256) - 128);
        }
        if (x != s.value || float(sum) != s.fp || (s.hw & 0x1000) ||
            s.hw != host[i & ~63u].hw) ++errors;
    }
    unsigned seen = 0;
    for (unsigned se = 0; se < 4; ++se) {
        printf("SE%u lanes", se);
        for (unsigned cu = 0; cu < 16; ++cu) {
            printf(" %u", counts[se][cu]);
            if (cu < EXPECTED_CUS / 4) {
                if (counts[se][cu]) ++seen;
            } else {
                errors += counts[se][cu];
            }
        }
        putchar('\n');
    }
    printf("%s checked=%u observed=%u errors=%u\n", address, N, seen, errors);
    return errors ? 1 : (seen == EXPECTED_CUS ? 0 : 2);
}
