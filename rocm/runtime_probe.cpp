// Startup probe only. It calls the version APIs and never selects a GPU.
#include <hip/hip_runtime_api.h>
#include <cstdio>
#ifdef VEGA_WITH_ROCBLAS
#include <rocblas/rocblas.h>
#endif

int main() {
    int version = 0;
    const hipError_t status = hipRuntimeGetVersion(&version);
    if (status != hipSuccess || version <= 0) {
        std::fprintf(stderr, "HIP version query failed: %s\n", hipGetErrorString(status));
        return 1;
    }
#ifdef VEGA_WITH_ROCBLAS
    char rocblas[128] = {};
    if (rocblas_get_version_string(rocblas, sizeof(rocblas)) != rocblas_status_success) {
        std::fputs("rocBLAS version query failed\n", stderr);
        return 1;
    }
    std::printf("HIP=%d\nrocBLAS=%s\n", version, rocblas);
#else
    std::printf("HIP=%d\n", version);
#endif
}
