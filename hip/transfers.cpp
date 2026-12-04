#include "collector_common.hpp"

struct Buffers {
    int device;void *a=nullptr,*b=nullptr,*host=nullptr,*readback=nullptr;hipStream_t stream=nullptr,other=nullptr;
    explicit Buffers(int d,size_t bytes):device(d){
        try {HC(hipSetDevice(device));HC(hipMalloc(&a,bytes));HC(hipMalloc(&b,bytes));
            HC(hipHostMalloc(&host,bytes,hipHostMallocPortable));HC(hipHostMalloc(&readback,bytes,hipHostMallocPortable));
            HC(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));HC(hipStreamCreateWithFlags(&other,hipStreamNonBlocking));}
        catch(...){close(false);throw;}
    }
    void close(bool checked=true){
        std::vector<hipError_t> errors;auto record=[&](hipError_t e){if(e!=hipSuccess)errors.push_back(e);};
        record(hipSetDevice(device));
        if(stream){record(hipStreamDestroy(stream));stream=nullptr;}if(other){record(hipStreamDestroy(other));other=nullptr;}
        if(a){record(hipFree(a));a=nullptr;}if(b){record(hipFree(b));b=nullptr;}
        if(host){record(hipHostFree(host));host=nullptr;}if(readback){record(hipHostFree(readback));readback=nullptr;}
        if(checked&&!errors.empty())throw std::runtime_error("HIP transfer resource cleanup failed");
    }
    ~Buffers(){close(false);}
};

int main(int argc,char** argv) try {
    if(argc==2&&std::string(argv[1])=="--describe"){
        std::puts("{\"collector\":\"hip-transfers\",\"architecture\":\"gfx900\",\"device_selection\":\"explicit index and PCI BDF\",\"maximum_bytes\":67108864,\"gpu_execution\":\"NOT_RUN\"}");return 0;}
    const Options o=options(argc,argv);
    for(const auto& d:o.devices)validate_selection(d,2*o.bytes);
    std::vector<unsigned char> expected(o.bytes),pageable(o.bytes);
    for(size_t i=0;i<o.bytes;++i)expected[i]=static_cast<unsigned char>((i*13+7)%251);
    std::vector<Measurement> rows;
    for(const auto& d:o.devices){
        Buffers r(d.index,o.bytes);std::memcpy(r.host,expected.data(),o.bytes);
        auto check_a=[&]{HC(hipMemcpy(r.readback,r.a,o.bytes,hipMemcpyDeviceToHost));verify_bytes(r.readback,expected.data(),o.bytes);};
        auto check_b=[&]{HC(hipMemcpy(r.readback,r.b,o.bytes,hipMemcpyDeviceToHost));verify_bytes(r.readback,expected.data(),o.bytes);};
        rows.push_back(measured("host_to_device","pageable_synchronous",d.bdf,o.bytes,o.repeats,
            [&]{HC(hipMemset(r.a,0xcd,o.bytes));},[&]{HC(hipMemcpy(r.a,expected.data(),o.bytes,hipMemcpyHostToDevice));},check_a));
        rows.push_back(measured("host_to_device","pinned_async",d.bdf,o.bytes,o.repeats,
            [&]{HC(hipMemset(r.a,0xcd,o.bytes));},[&]{HC(hipMemcpyAsync(r.a,r.host,o.bytes,hipMemcpyHostToDevice,r.stream));HC(hipStreamSynchronize(r.stream));},check_a));
        rows.push_back(measured("device_to_host","pageable_synchronous",d.bdf,o.bytes,o.repeats,
            [&]{std::memset(pageable.data(),0xcd,o.bytes);},[&]{HC(hipMemcpy(pageable.data(),r.a,o.bytes,hipMemcpyDeviceToHost));},
            [&]{verify_bytes(pageable.data(),expected.data(),o.bytes);}));
        rows.push_back(measured("device_to_host","pinned_async",d.bdf,o.bytes,o.repeats,
            [&]{std::memset(r.readback,0xcd,o.bytes);},[&]{HC(hipMemcpyAsync(r.readback,r.a,o.bytes,hipMemcpyDeviceToHost,r.stream));HC(hipStreamSynchronize(r.stream));},
            [&]{verify_bytes(r.readback,expected.data(),o.bytes);}));
        rows.push_back(measured("device_local_copy","device_to_device",d.bdf,o.bytes,o.repeats,
            [&]{HC(hipMemset(r.b,0xcd,o.bytes));},[&]{HC(hipMemcpyAsync(r.b,r.a,o.bytes,hipMemcpyDeviceToDevice,r.stream));HC(hipStreamSynchronize(r.stream));},check_b));
        rows.push_back(measured("concurrent_host_to_device","two_pinned_stream_submissions",d.bdf,2*o.bytes,o.repeats,
            [&]{HC(hipMemset(r.a,0xcd,o.bytes));HC(hipMemset(r.b,0xcd,o.bytes));},
            [&]{HC(hipMemcpyAsync(r.a,r.host,o.bytes,hipMemcpyHostToDevice,r.stream));HC(hipMemcpyAsync(r.b,r.host,o.bytes,hipMemcpyHostToDevice,r.other));HC(hipStreamSynchronize(r.stream));HC(hipStreamSynchronize(r.other));},
            [&]{check_a();check_b();}));
        r.close();
    }
    std::ostringstream peer_info;peer_info<<",\"peer_routes\":[";bool first=true;
    for(const auto& src:o.devices)for(const auto& dst:o.devices)if(src.index!=dst.index){
        Buffers a(src.index,o.bytes),b(dst.index,o.bytes);
        HC(hipSetDevice(src.index));HC(hipMemcpy(a.a,expected.data(),o.bytes,hipMemcpyHostToDevice));
        int capable=0;HC(hipDeviceCanAccessPeer(&capable,src.index,dst.index));
        rows.push_back(measured("inter_device_copy","explicit_host_staging",src.bdf+"->"+dst.bdf,o.bytes,o.repeats,
            [&]{HC(hipSetDevice(dst.index));HC(hipMemset(b.a,0xcd,o.bytes));},
            [&]{HC(hipSetDevice(src.index));HC(hipMemcpyAsync(a.host,a.a,o.bytes,hipMemcpyDeviceToHost,a.stream));HC(hipStreamSynchronize(a.stream));
                HC(hipSetDevice(dst.index));HC(hipMemcpyAsync(b.a,a.host,o.bytes,hipMemcpyHostToDevice,b.stream));HC(hipStreamSynchronize(b.stream));},
            [&]{HC(hipMemcpy(b.readback,b.a,o.bytes,hipMemcpyDeviceToHost));verify_bytes(b.readback,expected.data(),o.bytes);}));
        bool enabled=false,owned=false;
        if(capable){HC(hipSetDevice(src.index));const auto e=hipDeviceEnablePeerAccess(dst.index,0);if(e==hipSuccess){enabled=true;owned=true;}else if(e==hipErrorPeerAccessAlreadyEnabled){enabled=true;HC(hipGetLastError());}else HC(e);}
        try {
            if(enabled)rows.push_back(measured("inter_device_copy","peer_access_enabled_api",src.bdf+"->"+dst.bdf,o.bytes,o.repeats,
                [&]{HC(hipSetDevice(dst.index));HC(hipMemset(b.a,0xcd,o.bytes));HC(hipSetDevice(src.index));},
                [&]{HC(hipMemcpyPeerAsync(b.a,dst.index,a.a,src.index,o.bytes,a.stream));HC(hipStreamSynchronize(a.stream));},
                [&]{HC(hipSetDevice(dst.index));HC(hipMemcpy(b.readback,b.a,o.bytes,hipMemcpyDeviceToHost));verify_bytes(b.readback,expected.data(),o.bytes);}));
        }catch(...){if(owned){(void)hipSetDevice(src.index);(void)hipDeviceDisablePeerAccess(dst.index);}throw;}
        if(owned){HC(hipSetDevice(src.index));HC(hipDeviceDisablePeerAccess(dst.index));}
        if(!first)peer_info<<',';first=false;
        peer_info<<"{\"source\":"<<quoted(src.bdf)<<",\"destination\":"<<quoted(dst.bdf)<<",\"driver_peer_capable\":"<<(capable?"true":"false")
                 <<",\"numerical_peer_test\":"<<quoted(enabled?"PASS":"BLOCKED")<<",\"physical_transport\":\"UNOBSERVED\"}";
        a.close();b.close();
    }
    peer_info<<"],\"device_local_copy_traffic\":\"payload bytes exclude the additional destination write\",\"concurrent_physical_overlap\":\"UNOBSERVED\"";
    emit_measurements("HIP",o,rows,peer_info.str());return 0;
} catch(const std::exception& e){std::printf("{\"status\":\"FAIL\",\"reason\":%s,\"hardware_certification\":\"NOT_RUN\"}\n",quoted(e.what()).c_str());return 1;}
