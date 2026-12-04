// Native gfx900 sustained numerical load. Board limits and cooling are external prerequisites.
#include <hip/hip_runtime.h>
#include "collector_common.hpp"
#include <csignal>

volatile std::sig_atomic_t cancelled=0;
void request_stop(int){cancelled=1;}

__global__ void tiled_gemm(const float* a,const float* b,float* out,unsigned n){
    __shared__ float left[16][16],right[16][16];
    const unsigned x=threadIdx.x,y=threadIdx.y,row=blockIdx.y*16+y,col=blockIdx.x*16+x;
    float sum=0;
    for(unsigned tile=0;tile<n;tile+=16){
        left[y][x]=a[row*n+tile+x];right[y][x]=b[(tile+y)*n+col];__syncthreads();
        for(unsigned k=0;k<16;++k)sum=fmaf(left[y][k],right[k][x],sum);
        __syncthreads();
    }
    out[row*n+col]=sum;
}

struct Matrices {
    float *a=nullptr,*b=nullptr,*out=nullptr;
    void close(bool checked){
        bool bad=false;
        for(float** p:{&a,&b,&out})if(*p){bad|=hipFree(*p)!=hipSuccess;*p=nullptr;}
        if(checked&&bad)throw std::runtime_error("stability collector device cleanup failed");
    }
    ~Matrices(){close(false);}
};
int main(int argc,char**argv)try{
    if(argc==2&&std::string(argv[1])=="--describe"){
        std::puts("{\"collector\":\"gfx900-tiled-fp32-stability\",\"maximum_seconds\":86400,\"matrix_sizes\":[256,512,1024],\"gpu_execution\":\"NOT_RUN\"}");return 0;}
    Options selected;unsigned n=512;int seconds=0;
    for(int i=1;i<argc;++i){std::string key=argv[i];
        if(key=="--device"&&i+2<argc){int index=static_cast<int>(natural(argv[++i],0,255));std::string bdf=argv[++i];
            if(!canonical_bdf(bdf)||!selected.devices.empty())throw std::runtime_error("one exact index/BDF required");selected.devices.push_back({index,bdf});}
        else if(key=="--seconds"&&i+1<argc)seconds=static_cast<int>(natural(argv[++i],1,86400));
        else if(key=="--matrix"&&i+1<argc){n=static_cast<unsigned>(natural(argv[++i],256,1024));if(n!=256&&n!=512&&n!=1024)throw std::runtime_error("matrix must be 256, 512 or 1024");}
        else throw std::runtime_error("Usage: --device HIP_INDEX PCI_BDF --seconds 1..86400 [--matrix 256|512|1024]");
    }
    if(std::getenv("HSA_OVERRIDE_GFX_VERSION")||selected.devices.size()!=1||!seconds)throw std::runtime_error("native architecture, one exact device and bounded duration required");
    const size_t count=size_t(n)*n,bytes=count*sizeof(float);
    validate_selection(selected.devices[0],3*bytes);
    std::signal(SIGTERM,request_stop);std::signal(SIGINT,request_stop);
    std::vector<float>a(count),b(count),actual(count);float reference[7][5]{};
    for(unsigned row=0;row<n;++row)for(unsigned col=0;col<n;++col){
        a[size_t(row)*n+col]=static_cast<int>((row+2*col)%7)+1;
        b[size_t(row)*n+col]=static_cast<int>((3*row+col)%5)+1;
    }
    for(unsigned row=0;row<7;++row)for(unsigned col=0;col<5;++col)for(unsigned k=0;k<n;++k)
        reference[row][col]+=float(static_cast<int>((row+2*k)%7)+1)*float(static_cast<int>((3*k+col)%5)+1);
    Matrices m;HC(hipMalloc(&m.a,bytes));HC(hipMalloc(&m.b,bytes));HC(hipMalloc(&m.out,bytes));
    HC(hipMemcpy(m.a,a.data(),bytes,hipMemcpyHostToDevice));HC(hipMemcpy(m.b,b.data(),bytes,hipMemcpyHostToDevice));
    const auto begin=std::chrono::steady_clock::now();double elapsed=0,next_progress=15;size_t iterations=0;double kernel_seconds=0;
    while(!cancelled && elapsed<seconds){
        HC(hipMemset(m.out,0xcd,bytes));
        auto start=std::chrono::steady_clock::now();
        hipLaunchKernelGGL(tiled_gemm,dim3(n/16,n/16),dim3(16,16),0,0,m.a,m.b,m.out,n);
        HC(hipGetLastError());HC(hipDeviceSynchronize());
        kernel_seconds+=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        HC(hipMemcpy(actual.data(),m.out,bytes,hipMemcpyDeviceToHost));
        for(unsigned r=0;r<n;++r)for(unsigned c=0;c<n;++c)if(actual[size_t(r)*n+c]!=reference[r%7][c%5])throw std::runtime_error("sustained GEMM numerical mismatch");
        ++iterations;elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
        if(elapsed>=next_progress){std::fprintf(stderr,"{\"scope\":\"GPU_NUMERICAL_PROGRESS\",\"seconds\":%.6f,\"verified_iterations\":%zu}\n",elapsed,iterations);next_progress+=15;}
    }
    m.close(true);
    if(cancelled)throw std::runtime_error("stability workload cancelled; hardware state and thermal evidence require review");
    if(!iterations||!std::isfinite(kernel_seconds)||kernel_seconds<=0)throw std::runtime_error("invalid sustained measurements");
    std::printf("{\"status\":\"PASS\",\"scope\":\"GPU_NUMERICAL_PASS\",\"architecture\":\"gfx900\",\"bdf\":%s,\"hip_index\":%d,\"matrix\":%u,"
                "\"cancelled\":false,\"requested_seconds\":%d,\"observed_seconds\":%.9g,\"verified_iterations\":%zu,\"checked_outputs_per_iteration\":%zu,"
                "\"kernel_submit_and_sync_host_seconds\":%.9g,\"hardware_certification\":\"NOT_RUN\",\"thermal_qualification\":\"EXTERNAL_EVIDENCE_REQUIRED\"}\n",
                quoted(selected.devices[0].bdf).c_str(),selected.devices[0].index,n,seconds,elapsed,iterations,count,kernel_seconds);return 0;
}catch(const std::exception&e){std::printf("{\"status\":\"FAIL\",\"reason\":%s,\"hardware_certification\":\"NOT_RUN\"}\n",quoted(e.what()).c_str());return 1;}
