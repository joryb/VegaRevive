#include "collector_common.hpp"
#include <dlfcn.h>
#include "rccl_reference.hpp"

// Minimal public ABI subset, checked against ROCm/rccl commit
// 2f7ac66cd64c68d4af8bb4562ce193778a7e470e (rocm-6.4.3), src/nccl.h.in.
// Only stable float32/sum/communicator entry points are used; this is not a driver.
using Comm=void*;
struct Rccl {
    void* library=nullptr;
    int (*version)(int*);const char* (*error)(int);
    int (*init)(Comm*,int,const int*);int (*destroy)(Comm);int (*abort)(Comm);int (*async)(Comm,int*);
    int (*start)();int (*end)();
    int (*allreduce)(const void*,void*,size_t,int,int,Comm,hipStream_t);
    int (*allgather)(const void*,void*,size_t,int,Comm,hipStream_t);
    int (*reduce_scatter)(const void*,void*,size_t,int,int,Comm,hipStream_t);
    int (*broadcast)(const void*,void*,size_t,int,int,Comm,hipStream_t);
    int (*send)(const void*,size_t,int,int,Comm,hipStream_t);
    int (*recv)(void*,size_t,int,int,Comm,hipStream_t);
    template<class T> void symbol(T& value,const char* name) {
        value=reinterpret_cast<T>(dlsym(library,name));if(!value)throw std::runtime_error(std::string("RCCL symbol unavailable: ")+name);
    }
    Rccl(){
        library=dlopen("librccl.so.1",RTLD_NOW|RTLD_LOCAL);
        if(!library)throw std::runtime_error(std::string("RCCL loader: ")+dlerror());
        try {
            symbol(version,"ncclGetVersion");symbol(error,"ncclGetErrorString");symbol(init,"ncclCommInitAll");
            symbol(destroy,"ncclCommDestroy");symbol(abort,"ncclCommAbort");symbol(async,"ncclCommGetAsyncError");
            symbol(start,"ncclGroupStart");symbol(end,"ncclGroupEnd");symbol(allreduce,"ncclAllReduce");symbol(allgather,"ncclAllGather");
            symbol(reduce_scatter,"ncclReduceScatter");symbol(broadcast,"ncclBroadcast");symbol(send,"ncclSend");symbol(recv,"ncclRecv");
        }catch(...){dlclose(library);library=nullptr;throw;}
    }
    void check(int code){if(code)throw std::runtime_error(std::string("RCCL error: ")+error(code));}
    ~Rccl(){if(library)dlclose(library);}
};

struct Rank {
    int device;float *send=nullptr,*recv=nullptr;hipStream_t stream=nullptr;Comm comm=nullptr;
    Rank(int d,size_t elements):device(d){
        try{HC(hipSetDevice(device));HC(hipMalloc(&send,elements*sizeof(float)));HC(hipMalloc(&recv,elements*sizeof(float)));
            HC(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));}catch(...){close(nullptr,false);throw;}
    }
    Rank(const Rank&)=delete;Rank& operator=(const Rank&)=delete;
    void close(Rccl* api,bool success){
        bool failed=false;auto record=[&](hipError_t code){failed|=code!=hipSuccess;};
        record(hipSetDevice(device));
        if(comm&&api){int code=success?api->destroy(comm):api->abort(comm);comm=nullptr;failed|=code!=0;}
        if(stream){record(hipStreamDestroy(stream));stream=nullptr;}
        if(send){record(hipFree(send));send=nullptr;}if(recv){record(hipFree(recv));recv=nullptr;}
        if(success&&failed)throw std::runtime_error("RCCL/HIP resource cleanup failed");
    }
    ~Rank(){close(nullptr,false);}
};

int main(int argc,char**argv) try {
    if(argc==2&&std::string(argv[1])=="--describe"){
        std::puts("{\"collector\":\"rccl-numerical\",\"collectives\":[\"all_reduce\",\"all_gather\",\"reduce_scatter\",\"broadcast\",\"point_to_point\"],\"maximum_devices\":4,\"gpu_execution\":\"NOT_RUN\"}");return 0;}
    if(argc==2&&std::string(argv[1])=="--runtime-version"){
        Rccl api;int version=0;api.check(api.version(&version));
        std::printf("{\"status\":\"PASS\",\"scope\":\"RUNTIME_API_STARTUP\",\"rccl_version\":%d,\"gpu_execution\":\"NOT_RUN\"}\n",version);return 0;}
    const Options o=options(argc,argv);const int n=static_cast<int>(o.devices.size());const size_t count=o.bytes/sizeof(float);
    for(const auto& d:o.devices)validate_selection(d,2*o.bytes*n);
    Rccl api;int version=0;api.check(api.version(&version));
    std::vector<Rank*> ranks;std::vector<int> indices;std::vector<Comm> comms(n,nullptr);std::vector<Measurement> measurements;
    try {
        for(const auto& d:o.devices){ranks.push_back(new Rank(d.index,count*n));indices.push_back(d.index);}
        const int initialized=api.init(comms.data(),n,indices.data());
        for(int r=0;r<n;++r)ranks[r]->comm=comms[r];
        api.check(initialized);
        std::vector<float> host(count*n);
        for(int r=0;r<n;++r){for(size_t i=0;i<host.size();++i)host[i]=source_value(r,i);
            HC(hipSetDevice(ranks[r]->device));HC(hipMemcpy(ranks[r]->send,host.data(),host.size()*sizeof(float),hipMemcpyHostToDevice));}
        std::vector<std::string> operations={"all_reduce","all_gather","reduce_scatter","broadcast"};
        if(n>1)operations.push_back("point_to_point");
        for(const auto& op:operations){
            const size_t outputs=op=="all_gather"?count*n:count;
            auto prepare=[&]{for(auto* r:ranks){HC(hipSetDevice(r->device));HC(hipMemset(r->recv,0xcd,host.size()*sizeof(float)));}};
            auto execute=[&]{
                api.check(api.start());
                try{
                    for(int r=0;r<n;++r){auto* d=ranks[r];HC(hipSetDevice(d->device));
                        if(op=="all_reduce")api.check(api.allreduce(d->send,d->recv,count,7,0,d->comm,d->stream));
                        else if(op=="all_gather")api.check(api.allgather(d->send,d->recv,count,7,d->comm,d->stream));
                        else if(op=="reduce_scatter")api.check(api.reduce_scatter(d->send,d->recv,count,7,0,d->comm,d->stream));
                        else if(op=="broadcast")api.check(api.broadcast(d->send,d->recv,count,7,0,d->comm,d->stream));
                        else {api.check(api.send(d->send,count,7,(r+1)%n,d->comm,d->stream));
                              api.check(api.recv(d->recv,count,7,(r+n-1)%n,d->comm,d->stream));}
                    }
                }catch(...){api.end();throw;}
                api.check(api.end());
                for(auto* d:ranks){HC(hipSetDevice(d->device));HC(hipStreamSynchronize(d->stream));int error=0;api.check(api.async(d->comm,&error));api.check(error);}
            };
            auto validate=[&]{for(int r=0;r<n;++r){HC(hipSetDevice(ranks[r]->device));HC(hipMemcpy(host.data(),ranks[r]->recv,outputs*sizeof(float),hipMemcpyDeviceToHost));
                for(size_t i=0;i<outputs;++i)if(host[i]!=reference(op,r,i,n,count))throw std::runtime_error(op+" incorrect rank "+std::to_string(r)+" element "+std::to_string(i));}};
            measurements.push_back(measured(op,"RCCL_selected_transport_unobserved","all_selected_ranks",o.bytes,o.repeats,prepare,execute,validate));
        }
        for(auto* d:ranks)d->close(&api,true);
    }catch(...){for(auto* d:ranks){d->close(&api,false);delete d;}throw;}
    for(auto* d:ranks)delete d;
    std::string extra=",\"rccl_version\":"+std::to_string(version)+",\"transport\":\"UNOBSERVED; retain NCCL_DEBUG logs\",\"point_to_point\":"+quoted(n>1?"PASS":"BLOCKED_REQUIRES_TWO_DEVICES")+
                      ",\"bandwidth_convention\":\"input payload divided by complete collective wall time, not interconnect bus bandwidth\"";
    emit_measurements("RCCL",o,measurements,extra);return 0;
}catch(const std::exception& e){std::printf("{\"status\":\"FAIL\",\"reason\":%s,\"hardware_certification\":\"NOT_RUN\"}\n",quoted(e.what()).c_str());return 1;}
