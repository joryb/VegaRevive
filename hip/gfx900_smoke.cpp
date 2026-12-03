#include <hip/hip_runtime.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#ifdef VEGA_WITH_ROCBLAS
#include <rocblas/rocblas.h>
#endif
#ifdef VEGA_WITH_HIPBLAS
#include <hipblas/hipblas.h>
#endif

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

#ifdef VEGA_WITH_ROCBLAS
static void blas_check(rocblas_status status, const char *operation) {
    if (status != rocblas_status_success) {
        std::fprintf(stderr, "FAIL: rocBLAS %s: %d\n", operation, status);
        std::exit(1);
    }
}

static void rocblas_sgemm_probe(int m, int n, int k, const float *a, const float *b, float *c) {
    rocblas_handle handle;
    blas_check(rocblas_create_handle(&handle), "create handle");
    const float alpha = 1, beta = 0;
    blas_check(rocblas_sgemm(handle, rocblas_operation_none, rocblas_operation_none, m, n, k,
                             &alpha, a, m, b, k, &beta, c, m), "sgemm");
    check(hipDeviceSynchronize(), "synchronize rocBLAS sgemm");
    blas_check(rocblas_destroy_handle(handle), "destroy handle");
}

#ifdef VEGA_WITH_HIPBLAS
static void hipblas_check(hipblasStatus_t status, const char *operation) {
    if (status != HIPBLAS_STATUS_SUCCESS) {
        std::fprintf(stderr, "FAIL: hipBLAS %s: %s\n", operation, hipblasStatusToString(status));
        std::exit(1);
    }
}

static void hipblas_sgemm_probe(int m, int n, int k, const float *a, const float *b, float *c) {
    hipblasHandle_t handle;
    hipblas_check(hipblasCreate(&handle), "create handle");
    const float alpha = 1, beta = 0;
    hipblas_check(hipblasSgemm(handle, HIPBLAS_OP_N, HIPBLAS_OP_N, m, n, k,
                              &alpha, a, m, b, k, &beta, c, m), "sgemm");
    check(hipDeviceSynchronize(), "synchronize hipBLAS sgemm");
    hipblas_check(hipblasDestroy(handle), "destroy handle");
}
#endif

using GemmProbe = void (*)(int, int, int, const float *, const float *, float *);

static void verify_sgemm(const char *backend, GemmProbe compute) {
    constexpr int m = 64, n = 96, k = 32;
    std::vector<float> a(m * k), b(k * n), output(m * n);
    for (size_t i = 0; i < a.size(); ++i) a[i] = static_cast<int>(i % 11) - 5;
    for (size_t i = 0; i < b.size(); ++i) b[i] = static_cast<int>(i % 7) - 3;
    float *da, *db, *dc;
    check(hipMalloc(&da, a.size() * sizeof(float)), "allocate matrix A");
    check(hipMalloc(&db, b.size() * sizeof(float)), "allocate matrix B");
    check(hipMalloc(&dc, output.size() * sizeof(float)), "allocate matrix C");
    check(hipMemcpy(da, a.data(), a.size() * sizeof(float), hipMemcpyHostToDevice), "copy matrix A");
    check(hipMemcpy(db, b.data(), b.size() * sizeof(float), hipMemcpyHostToDevice), "copy matrix B");
    compute(m, n, k, da, db, dc);
    check(hipMemcpy(output.data(), dc, output.size() * sizeof(float), hipMemcpyDeviceToHost), "read matrix C");
    check(hipFree(da), "free matrix A");
    check(hipFree(db), "free matrix B");
    check(hipFree(dc), "free matrix C");
    for (int col = 0; col < n; ++col) {
        for (int row = 0; row < m; ++row) {
            float expected = 0;
            for (int i = 0; i < k; ++i) expected += a[row + i * m] * b[i + col * k];
            if (output[row + col * m] != expected) {
                std::fprintf(stderr, "FAIL: %s sgemm result differs at row %d, col %d\n", backend, row, col);
                std::exit(1);
            }
        }
    }
}
#endif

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
    const char *blas_status = "NOT_RUN";
    const char *hipblas_status = "NOT_RUN";
#ifdef VEGA_WITH_ROCBLAS
    verify_sgemm("rocBLAS", rocblas_sgemm_probe);
    blas_status = "PASS";
#endif
#ifdef VEGA_WITH_HIPBLAS
    verify_sgemm("hipBLAS", hipblas_sgemm_probe);
    hipblas_status = "PASS";
#endif
    std::printf("{\"status\":\"PASS\",\"device_index\":%ld,\"architecture\":\"gfx900\","
                "\"checked_elements\":%zu,\"visible_devices\":%d,\"bdf\":\"%s\","
                "\"rocblas_sgemm\":\"%s\",\"hipblas_sgemm\":\"%s\"}\n",
                device, elements, count, bdf, blas_status, hipblas_status);
}
