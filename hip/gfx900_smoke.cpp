#include <hip/hip_runtime.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

static void check(hipError_t status, const char *operation) {
    if (status != hipSuccess) {
        std::fprintf(stderr, "FAIL: %s: %s\n", operation, hipGetErrorString(status));
        std::exit(1);
    }
}

__global__ void add_vectors(const float *x, const float *y, float *out, size_t count) {
    const size_t n = blockIdx.x * blockDim.x + threadIdx.x;
    if (n < count) out[n] = x[n] + y[n];
}

int main(int argc, char **argv) {
    if (std::getenv("HSA_OVERRIDE_GFX_VERSION") || (argc != 2 && argc != 3)) {
        std::fputs("Use an explicit device index and native architecture detection.\n", stderr);
        return 64;
    }
    char *end = nullptr;
    const long device = std::strtol(argv[1], &end, 10);
    if (end == argv[1] || *end != '\0') return 64;
    int count = 0;
    const hipError_t enumeration = hipGetDeviceCount(&count);
    if (enumeration == hipErrorNoDevice || (enumeration == hipSuccess && count == 0)) {
        std::puts("{\"status\":\"BLOCKED\",\"reason\":\"no HIP device\"}");
        return 2;
    }
    check(enumeration, "hipGetDeviceCount");
    if (device < 0 || device >= count) return 64;
    hipDeviceProp_t info{};
    check(hipGetDeviceProperties(&info, static_cast<int>(device)), "hipGetDeviceProperties");
    const std::string arch(info.gcnArchName);
    if (arch != "gfx900" && arch.rfind("gfx900:", 0) != 0) {
        std::puts("{\"status\":\"BLOCKED\",\"reason\":\"selected device is not native gfx900\"}");
        return 2;
    }
    check(hipSetDevice(static_cast<int>(device)), "hipSetDevice");
    char bdf[32]{};
    check(hipDeviceGetPCIBusId(bdf, sizeof(bdf), static_cast<int>(device)), "hipDeviceGetPCIBusId");
    if (argc == 3 && std::string(bdf) != argv[2]) {
        std::fputs("FAIL: HIP device index resolved to a different PCI address.\n", stderr);
        return 1;
    }
    constexpr size_t elements = 1 << 20;
    constexpr size_t bytes = elements * sizeof(float);
    std::vector<float> x(elements), y(elements), result(elements);
    for (size_t i = 0; i < elements; ++i) {
        x[i] = static_cast<float>(i % 251);
        y[i] = static_cast<float>(i % 17) * 0.5f;
    }
    float *dx = nullptr, *dy = nullptr, *dz = nullptr;
    check(hipMalloc(&dx, bytes), "allocate x");
    check(hipMalloc(&dy, bytes), "allocate y");
    check(hipMalloc(&dz, bytes), "allocate result");
    check(hipMemcpy(dx, x.data(), bytes, hipMemcpyHostToDevice), "copy x");
    check(hipMemcpy(dy, y.data(), bytes, hipMemcpyHostToDevice), "copy y");
    hipLaunchKernelGGL(add_vectors, dim3(elements / 256), dim3(256), 0, 0, dx, dy, dz, elements);
    check(hipGetLastError(), "launch add_vectors");
    check(hipDeviceSynchronize(), "synchronize add_vectors");
    check(hipMemcpy(result.data(), dz, bytes, hipMemcpyDeviceToHost), "read result");
    check(hipFree(dx), "free x");
    check(hipFree(dy), "free y");
    check(hipFree(dz), "free result");
    for (size_t i = 0; i < elements; ++i) {
        if (result[i] != x[i] + y[i]) {
            std::fprintf(stderr, "FAIL: GPU and CPU results differ at element %zu\n", i);
            return 1;
        }
    }
    std::printf("{\"status\":\"PASS\",\"device_index\":%ld,\"architecture\":\"gfx900\","
                "\"checked_elements\":%zu,\"visible_devices\":%d,\"bdf\":\"%s\"}\n", device, elements, count, bdf);
}
