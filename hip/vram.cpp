// Allocated-buffer VRAM pattern test. It does not certify unallocated HBM2 cells.
#include <hip/hip_runtime.h>
#include "collector_common.hpp"
#include <cstdint>

__host__ __device__ uint32_t expected_word(uint32_t index,unsigned pattern){
    switch(pattern){case 0:return 0;case 1:return 0xffffffffu;case 2:return 0xaaaaaaaau;case 3:return 0x55555555u;
        case 4:return index*2654435761u;default:return ~(index*2654435761u);}
}
__global__ void fill_pattern(uint32_t* output,size_t words,unsigned pattern){
    size_t index=size_t(blockIdx.x)*blockDim.x+threadIdx.x;
    if(index<words)output[index]=expected_word(uint32_t(index),pattern);
}
struct Allocation{
    uint32_t* pointer=nullptr;
    ~Allocation(){if(pointer)(void)hipFree(pointer);}
    void close(){auto* current=pointer;pointer=nullptr;HC(hipFree(current));}
};
int main(int argc,char**argv)try{
    if(argc==2&&std::string(argv[1])=="--describe"){
        std::puts("{\"collector\":\"gfx900-vram-patterns\",\"maximum_bytes\":268435456,\"patterns\":6,\"coverage\":\"allocated_buffer_only\",\"gpu_execution\":\"NOT_RUN\"}");return 0;}
    Selection selected{0,""};bool has_device=false;size_t bytes=64*1024*1024;
    for(int i=1;i<argc;++i){std::string key=argv[i];
        if(key=="--device"&&i+2<argc&&!has_device){selected.index=int(natural(argv[++i],0,255));selected.bdf=argv[++i];has_device=true;}
        else if(key=="--bytes"&&i+1<argc)bytes=natural(argv[++i],1048576,268435456);
        else throw std::runtime_error("Usage: --device HIP_INDEX PCI_BDF [--bytes 1048576..268435456]");
    }
    if(!has_device||!canonical_bdf(selected.bdf)||bytes%4||std::getenv("HSA_OVERRIDE_GFX_VERSION"))
        throw std::runtime_error("one native device and aligned byte count required");
    validate_selection(selected,bytes);
    Allocation allocation;HC(hipMalloc(&allocation.pointer,bytes));
    const size_t words=bytes/4,chunk=262144;std::vector<uint32_t> host(chunk);
    const auto start=std::chrono::steady_clock::now();
    for(unsigned pattern=0;pattern<6;++pattern){
        HC(hipMemset(allocation.pointer,0xcd,bytes));
        hipLaunchKernelGGL(fill_pattern,dim3((words+255)/256),dim3(256),0,0,allocation.pointer,words,pattern);
        HC(hipGetLastError());HC(hipDeviceSynchronize());
        for(size_t begin=0;begin<words;begin+=chunk){
            const size_t count=std::min(chunk,words-begin);
            HC(hipMemcpy(host.data(),allocation.pointer+begin,count*4,hipMemcpyDeviceToHost));
            for(size_t i=0;i<count;++i)if(host[i]!=expected_word(uint32_t(begin+i),pattern))
                throw std::runtime_error("VRAM pattern mismatch at word "+std::to_string(begin+i));
        }
    }
    allocation.close();
    const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::printf("{\"status\":\"PASS\",\"scope\":\"GPU_NUMERICAL_PASS\",\"architecture\":\"gfx900\",\"bdf\":%s,\"hip_index\":%d,\"allocated_bytes\":%zu,\"patterns\":6,\"checked_words\":%zu,\"elapsed_seconds\":%.9g,\"coverage\":\"allocated_buffer_only\",\"full_hbm_integrity\":\"NOT_TESTED\",\"hardware_certification\":\"NOT_RUN\"}\n",quoted(selected.bdf).c_str(),selected.index,bytes,words*6,seconds);
    return 0;
}catch(const std::exception&e){std::printf("{\"status\":\"FAIL\",\"reason\":%s,\"hardware_certification\":\"NOT_RUN\"}\n",quoted(e.what()).c_str());return 1;}
