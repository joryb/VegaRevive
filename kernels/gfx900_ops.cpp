// Bounded native Vega 10 microkernels for compile inspection and on-card correctness.
#include <hip/hip_fp16.h>
#include <hip/hip_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <vector>
#include "vega_compute.hpp"
#ifndef VEGA_DIAGNOSTIC_ARCH
#define VEGA_DIAGNOSTIC_ARCH "gfx900"
#endif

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

static void close(float actual, float expected) {
    if (!std::isfinite(actual) || std::fabs(actual-expected) > 2e-5f * (1+std::fabs(expected))) {
        std::fprintf(stderr, "numerical mismatch: %.9g != %.9g\n", actual, expected);
        std::exit(1);
    }
}

static void library_correctness() {
    constexpr int m=19, n=23, k=37, count=3*37;
    std::vector<float> a(m*k), b(k*n), output(m*n);
    std::vector<__half> ah(m*k), bh(k*n);
    for (int i=0;i<m*k;++i) ah[i]=__float2half(a[i]=float(i%17-8)*0.125f);
    for (int i=0;i<k*n;++i) bh[i]=__float2half(b[i]=float(i%13-6)*0.25f);
    float *da, *db, *dc; __half *dh, *di;
    check(hipMalloc(&da,a.size()*sizeof(float)));check(hipMalloc(&db,b.size()*sizeof(float)));
    check(hipMalloc(&dc,output.size()*sizeof(float)));
    check(hipMalloc(&dh,ah.size()*sizeof(__half)));check(hipMalloc(&di,bh.size()*sizeof(__half)));
    check(hipMemcpy(da,a.data(),a.size()*sizeof(float),hipMemcpyHostToDevice));
    check(hipMemcpy(db,b.data(),b.size()*sizeof(float),hipMemcpyHostToDevice));
    check(hipMemcpy(dh,ah.data(),ah.size()*sizeof(__half),hipMemcpyHostToDevice));
    check(hipMemcpy(di,bh.data(),bh.size()*sizeof(__half),hipMemcpyHostToDevice));
    for (int half=0;half<2;++half) {
        if (half) hipLaunchKernelGGL(vega::gemm<__half>,dim3((n+15)/16,(m+15)/16),dim3(16,16),0,0,dh,di,dc,m,n,k);
        else hipLaunchKernelGGL(vega::gemm<float>,dim3((n+15)/16,(m+15)/16),dim3(16,16),0,0,da,db,dc,m,n,k);
        check(hipGetLastError());check(hipMemcpy(output.data(),dc,output.size()*sizeof(float),hipMemcpyDeviceToHost));
        for (int row=0;row<m;++row) for(int col=0;col<n;++col) {
            float sum=0;for(int j=0;j<k;++j)sum+=a[row*k+j]*b[j*n+col];close(output[row*n+col],sum);
        }
    }
    check(hipFree(da));check(hipFree(db));check(hipFree(dc));check(hipFree(dh));check(hipFree(di));
    float x[count], y[count], scales[3]={0.125f,0.5f,2.0f};int8_t q[count];
    for (int i=0;i<count;++i) { x[i]=float(i%29-14)*0.5f;q[i]=int8_t(i%256-128); }
    float *dx,*dy,*ds;int8_t *dq;
    check(hipMalloc(&dx,sizeof(x)));check(hipMalloc(&dy,sizeof(y)));
    check(hipMalloc(&ds,sizeof(scales)));check(hipMalloc(&dq,sizeof(q)));
    check(hipMemcpy(dx,x,sizeof(x),hipMemcpyHostToDevice));check(hipMemcpy(ds,scales,sizeof(scales),hipMemcpyHostToDevice));
    check(hipMemcpy(dq,q,sizeof(q),hipMemcpyHostToDevice));
    hipLaunchKernelGGL(vega::dequant_i8,dim3(2),dim3(64),0,0,dq,ds,dy,3,37);
    check(hipGetLastError());check(hipMemcpy(y,dy,sizeof(y),hipMemcpyDeviceToHost));
    for(int i=0;i<count;++i)close(y[i],q[i]*scales[i/37]);
    hipLaunchKernelGGL(vega::silu,dim3(2),dim3(64),0,0,dx,dy,count);
    check(hipGetLastError());check(hipMemcpy(y,dy,sizeof(y),hipMemcpyDeviceToHost));
    for(int i=0;i<count;++i)close(y[i],x[i]/(1+std::exp(-x[i])));
    for(int soft=0;soft<2;++soft) {
        if(soft)hipLaunchKernelGGL(vega::row_reduce<true>,dim3(3),dim3(64),0,0,dx,dy,37,1e-5f);
        else hipLaunchKernelGGL(vega::row_reduce<false>,dim3(3),dim3(64),0,0,dx,dy,37,1e-5f);
        check(hipGetLastError());check(hipMemcpy(y,dy,sizeof(y),hipMemcpyDeviceToHost));
        for(int row=0;row<3;++row) {
            double sum=0,max=-INFINITY;
            for(int j=0;j<37;++j)max=std::fmax(max,x[row*37+j]);
            for(int j=0;j<37;++j)sum+=soft ? std::exp(double(x[row*37+j])-max) : double(x[row*37+j])*x[row*37+j];
            for(int j=0;j<37;++j)close(y[row*37+j],soft ? std::exp(double(x[row*37+j])-max)/sum : x[row*37+j]/std::sqrt(sum/37+1e-5));
        }
    }
    check(hipFree(dx));check(hipFree(dy));check(hipFree(ds));check(hipFree(dq));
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
    if (std::strncmp(properties.gcnArchName, VEGA_DIAGNOSTIC_ARCH, 6) ||
        (properties.gcnArchName[6] && properties.gcnArchName[6] != ':')) return 2;
    char bdf[32]{};
    check(hipDeviceGetPCIBusId(bdf, sizeof(bdf), static_cast<int>(index)));
    if (std::strcmp(bdf, argv[2])) return 2;
    check(hipSetDevice(static_cast<int>(index)));
    library_correctness();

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
    std::printf("{\"status\":\"PASS\",\"architecture\":\"%s\",\"bdf\":\"%s\","
                "\"fp16_values\":128,\"q4_values\":64,\"gemm_values\":874,"
                "\"dequant_i8_values\":111,\"silu_values\":111,\"softmax_values\":111,\"rms_norm_values\":111}\n", VEGA_DIAGNOSTIC_ARCH, bdf);
}
