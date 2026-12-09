// Scalable allocated-buffer integrity test. Run through the thermal supervisor.
#include <hip/hip_runtime.h>
#include "collector_common.hpp"
#include <cstdint>
#include <memory>
#include <numeric>

struct Errors { unsigned long long count; unsigned long long address[16]; uint32_t expected[16],actual[16]; };
__host__ __device__ uint32_t pattern_word(size_t index,unsigned pattern,uint32_t seed){
    if(pattern<4){const uint32_t fixed[]={0,0xffffffffu,0xaaaaaaaau,0x55555555u};return fixed[pattern];}
    if(pattern<36)return uint32_t(1)<<(pattern-4);
    // Deterministic pseudorandom data depends on the full virtual word offset.
    uint64_t x=uint64_t(index)+0x9e3779b97f4a7c15ULL+seed;
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;
    return uint32_t(x^(x>>31));
}
__global__ void fill(uint32_t* data,size_t words,size_t base,unsigned pattern,uint32_t seed,size_t stride){
    for(size_t t=size_t(blockIdx.x)*blockDim.x+threadIdx.x;t<words;t+=size_t(gridDim.x)*blockDim.x){
        size_t i=t*stride%words;data[i]=pattern_word(base+i,pattern,seed);
    }
}
__global__ void verify(uint32_t* data,size_t words,size_t base,unsigned pattern,uint32_t seed,size_t stride,bool inverted,bool invert,Errors* errors){
    for(size_t t=size_t(blockIdx.x)*blockDim.x+threadIdx.x;t<words;t+=size_t(gridDim.x)*blockDim.x){
        size_t i=t*stride%words;uint32_t expected=pattern_word(base+i,pattern,seed);if(inverted)expected=~expected;
        uint32_t value=data[i];
        if(value!=expected){auto n=atomicAdd(&errors->count,1ULL);if(n<16){errors->address[n]=reinterpret_cast<unsigned long long>(data+i);errors->expected[n]=expected;errors->actual[n]=value;}}
        if(invert)data[i]=~expected;
    }
}
struct Region { uint32_t* data=nullptr;size_t bytes=0,base=0; ~Region(){if(data)(void)hipFree(data);} };
int main(int argc,char**argv)try{
    if(argc==2&&std::string(argv[1])=="--describe"){
        std::puts("{\"collector\":\"vega-vram-integrity\",\"coverage_max_percent\":95,\"patterns\":40,\"verification\":\"GPU moving inversions, walking bits, pseudorandom, coprime strides\",\"requires_external_thermal_supervision\":true,\"gpu_execution\":\"NOT_RUN\"}");return 0;}
    Selection selected{0,""};bool has_device=false;size_t bytes=0,reserve=256*1024*1024,region_bytes=256*1024*1024;
    unsigned coverage=90,seconds=0;
    for(int i=1;i<argc;++i){std::string key=argv[i];
        if(key=="--device"&&i+2<argc&&!has_device){selected.index=int(natural(argv[++i],0,255));selected.bdf=argv[++i];has_device=true;}
        else if(key=="--bytes"&&i+1<argc)bytes=natural(argv[++i],1048576,size_t(1)<<40);
        else if(key=="--coverage"&&i+1<argc)coverage=natural(argv[++i],1,95);
        else if(key=="--reserve-mib"&&i+1<argc)reserve=natural(argv[++i],64,1048576)*1024*1024;
        else if(key=="--region-mib"&&i+1<argc)region_bytes=natural(argv[++i],1,1024)*1024*1024;
        else if(key=="--seconds"&&i+1<argc)seconds=natural(argv[++i],0,86400);
        else throw std::runtime_error("Usage: --device HIP_INDEX PCI_BDF [--coverage 1..95 | --bytes N] [--reserve-mib N] [--region-mib N] [--seconds N]; external thermal supervision required");
    }
    if(!has_device||!canonical_bdf(selected.bdf)||bytes%4)throw std::runtime_error("one explicit native device and aligned byte count required");
    if(!std::getenv("VEGAREVIVE_THERMAL_SUPERVISED"))throw std::runtime_error("run via attended VegaRevive thermal supervision; standalone execution not admitted");
    validate_selection(selected,0);
    size_t free=0,total=0;HC(hipMemGetInfo(&free,&total));
    if(free<=reserve+1048576)throw std::runtime_error("insufficient available VRAM after reserve");
    const size_t budget=std::min(free/100*coverage,free-reserve);
    if(!bytes)bytes=budget/4096*4096;
    if(bytes>budget)throw std::runtime_error("requested bytes exceed coverage/reserve budget");
    std::vector<std::unique_ptr<Region>> regions;
    for(size_t allocated=0;allocated<bytes;){
        auto region=std::make_unique<Region>();region->bytes=std::min(region_bytes,bytes-allocated);region->base=allocated/4;
        HC(hipMalloc(&region->data,region->bytes));allocated+=region->bytes;regions.push_back(std::move(region));
    }
    Errors* device_errors=nullptr;HC(hipMalloc(&device_errors,sizeof(Errors)));Errors errors{};
    const auto start=std::chrono::steady_clock::now();size_t iterations=0;unsigned long long checked=0;bool failed=false;
    do{
        HC(hipMemset(device_errors,0,sizeof(Errors)));
        // Each pattern is installed across ALL regions before verification.
        // This also detects aliases between simultaneously allocated regions.
        for(unsigned p=0;p<40&&!failed;++p){
            size_t stride=(p%3==0?1:p%3==1?17:257);uint32_t seed=uint32_t(iterations*4+p);
            for(const auto& r:regions){size_t words=r->bytes/4,s=stride;while(std::gcd(s,words)!=1)s+=2;
                hipLaunchKernelGGL(fill,dim3(std::min(size_t(65535),(words+255)/256)),dim3(256),0,0,r->data,words,r->base,p,seed,s);HC(hipGetLastError());}
            HC(hipDeviceSynchronize());
            for(int inverse=0;inverse<2;++inverse){
                for(const auto& r:regions){size_t words=r->bytes/4,s=stride;while(std::gcd(s,words)!=1)s+=2;
                    hipLaunchKernelGGL(verify,dim3(std::min(size_t(65535),(words+255)/256)),dim3(256),0,0,r->data,words,r->base,p,seed,s,inverse!=0,inverse==0,device_errors);HC(hipGetLastError());checked+=words;}
                HC(hipDeviceSynchronize());
            }
            HC(hipMemcpy(&errors,device_errors,sizeof(errors),hipMemcpyDeviceToHost));failed=errors.count!=0;
        }
        ++iterations;
    }while(!failed&&std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<seconds);
    HC(hipFree(device_errors));
    hipDeviceProp_t prop{};HC(hipGetDeviceProperties(&prop,selected.index));
    std::printf("{\"status\":\"%s\",\"scope\":\"GPU_NUMERICAL_%s\",\"architecture\":%s,\"bdf\":%s,\"hip_index\":%d,\"allocated_bytes\":%zu,\"available_bytes_at_start\":%zu,\"total_bytes\":%zu,\"coverage_percent_of_available\":%.6f,\"regions\":%zu,\"patterns\":40,\"checked_words\":%llu,\"iterations\":%zu,\"mismatches\":%llu,\"mismatch_samples\":[",failed?"FAIL":"PASS",failed?"FAIL":"PASS",quoted(std::string(prop.gcnArchName).substr(0,std::string(prop.gcnArchName).find(':'))).c_str(),quoted(selected.bdf).c_str(),selected.index,bytes,free,total,100.0*bytes/free,regions.size(),checked,iterations,errors.count);
    for(size_t n=0;n<std::min(16ULL,errors.count);++n){if(n)std::putchar(',');std::printf("{\"virtual_address\":%llu,\"expected\":%u,\"actual\":%u}",errors.address[n],errors.expected[n],errors.actual[n]);}
    std::printf("],\"elapsed_seconds\":%.9g,\"coverage\":\"allocated_buffer_only\",\"full_hbm_integrity\":\"NOT_TESTED\",\"hardware_certification\":\"NOT_RUN\"}\n",std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count());
    return failed?1:0;
}catch(const std::exception&e){std::printf("{\"status\":\"FAIL\",\"reason\":%s,\"hardware_certification\":\"NOT_RUN\"}\n",quoted(e.what()).c_str());return 1;}
