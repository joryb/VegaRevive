// Shared bounded host-side HIP collector helpers. No tuning or firmware writes.
#pragma once
#include <hip/hip_runtime_api.h>
#include <algorithm>
#include <chrono>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

inline void hc(hipError_t error, const char* what) {
    if (error != hipSuccess) throw std::runtime_error(std::string(what) + ": " + hipGetErrorString(error));
}
#define HC(call) hc((call), #call)
inline std::string quoted(const std::string& value) {
    std::string result="\"";
    const char* digits="0123456789abcdef";
    for (unsigned char c:value) {
        if (c=='"' || c=='\\') {result+='\\';result+=c;}
        else if (c<32) {result+="\\u00";result+=digits[c>>4];result+=digits[c&15];}
        else result+=c;
    }
    return result+'"';
}
inline size_t natural(const char* arg, size_t low, size_t high) {
    if (!*arg || *arg=='-' || *arg=='+') throw std::runtime_error("unsigned decimal argument required");
    char* end=nullptr;
    errno=0;
    unsigned long long n=std::strtoull(arg,&end,10);
    if(errno || *end || n<low || n>high) throw std::runtime_error("numeric argument outside collector bounds");
    return static_cast<size_t>(n);
}
inline bool canonical_bdf(const std::string& s) {
    if(s.size()!=12 || s[4]!=':' || s[7]!=':' || s[10]!='.' || s[8]>'1' || s[11]>'7') return false;
    for(size_t i=0;i<s.size();++i) if(i!=4 && i!=7 && i!=10 && !((s[i]>='0'&&s[i]<='9')||(s[i]>='a'&&s[i]<='f'))) return false;
    return true;
}
struct Selection {int index;std::string bdf;};
struct Options {std::vector<Selection> devices;size_t bytes=4*1024*1024;int repeats=5;};
inline Options options(int argc,char** argv) {
    Options out;
    if(std::getenv("HSA_OVERRIDE_GFX_VERSION")) throw std::runtime_error("architecture spoofing is prohibited");
    for(int i=1;i<argc;++i) {
        std::string key=argv[i];
        if(key=="--device" && i+2<argc) {
            int index=static_cast<int>(natural(argv[++i],0,255));
            std::string bdf=argv[++i];
            if(!canonical_bdf(bdf)) throw std::runtime_error("canonical PCI BDF required");
            for(const auto& d:out.devices) if(d.index==index || d.bdf==bdf) throw std::runtime_error("duplicate or ambiguous device");
            out.devices.push_back({index,bdf});
        } else if(key=="--bytes" && i+1<argc) out.bytes=natural(argv[++i],4096,64*1024*1024);
        else if(key=="--repeats" && i+1<argc) out.repeats=static_cast<int>(natural(argv[++i],3,50));
        else throw std::runtime_error("Usage: --device INDEX PCI_BDF [--device INDEX PCI_BDF ...] [--bytes 4096..67108864] [--repeats 3..50]");
    }
    if(out.devices.empty() || out.devices.size()>4 || out.bytes%sizeof(float)) throw std::runtime_error("one to four devices and four-byte-aligned size required");
    return out;
}
inline void validate_selection(const Selection& d, size_t needed) {
    int count=0;
    HC(hipGetDeviceCount(&count));
    if(d.index<0 || d.index>=count) throw std::runtime_error("selected HIP device is unavailable");
    hipDeviceProp_t prop{};
    HC(hipGetDeviceProperties(&prop,d.index));
    const std::string arch(prop.gcnArchName);
    if(arch!="gfx900" && arch.rfind("gfx900:",0)!=0) throw std::runtime_error("native gfx900 architecture required");
    char bdf[64]{};
    HC(hipDeviceGetPCIBusId(bdf,sizeof(bdf),d.index));
    if(d.bdf!=bdf) throw std::runtime_error("HIP index resolved to a different PCI device");
    HC(hipSetDevice(d.index));
    size_t free=0,total=0;
    HC(hipMemGetInfo(&free,&total));
    if(needed>free || free-needed<64*1024*1024) throw std::runtime_error("insufficient device memory plus 64MiB reserve");
}
struct Measurement {
    std::string operation,route,bdf;size_t bytes;std::vector<double> seconds;
    std::string json() const {
        if(seconds.size()<3) throw std::runtime_error("at least three measurements required");
        std::ostringstream s;s.precision(12);
        s<<"{\"operation\":"<<quoted(operation)<<",\"route\":"<<quoted(route)<<",\"bdf\":"<<quoted(bdf)
         <<",\"status\":\"PASS\",\"correctness\":\"PASS\",\"payload_bytes_per_trial\":"<<bytes
         <<",\"timing\":\"end_to_end_host_monotonic\",\"seconds\":[";
        auto sorted=seconds;std::sort(sorted.begin(),sorted.end());
        const double middle=(sorted[(sorted.size()-1)/2]+sorted[sorted.size()/2])/2;
        for(size_t i=0;i<seconds.size();++i){if(!std::isfinite(seconds[i])||seconds[i]<=0)throw std::runtime_error("invalid timing");if(i)s<<',';s<<seconds[i];}
        s<<"],\"median_seconds\":"<<middle<<",\"payload_GB_per_s\":"<<bytes/middle/1e9<<'}';return s.str();
    }
};
inline Measurement measured(std::string op,std::string route,std::string bdf,size_t bytes,int repeats,
                             const std::function<void()>& prepare,const std::function<void()>& execute,
                             const std::function<void()>& validate) {
    Measurement m{op,route,bdf,bytes,{}};
    for(int sample=-1;sample<repeats;++sample) {
        prepare();auto start=std::chrono::steady_clock::now();execute();
        const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        validate();if(sample>=0)m.seconds.push_back(seconds);
    }
    return m;
}
inline void verify_bytes(const void* actual,const void* expected,size_t bytes) {
    if(std::memcmp(actual,expected,bytes)) throw std::runtime_error("transfer numerical/byte comparison failed");
}
inline void emit_measurements(const std::string& backend,const Options& opts,const std::vector<Measurement>& rows,const std::string& extra="") {
    std::ostringstream s;s<<"{\"status\":\"PASS\",\"backend\":"<<quoted(backend)<<",\"scope\":"
        <<quoted(opts.devices.size()>1?"multi_gpu_execution":"physical_gpu_execution")<<",\"architecture\":\"gfx900\",\"hardware_certification\":\"NOT_RUN\",\"devices\":[";
    for(size_t i=0;i<opts.devices.size();++i){if(i)s<<',';s<<"{\"hip_index\":"<<opts.devices[i].index<<",\"bdf\":"<<quoted(opts.devices[i].bdf)<<'}';}
    s<<"],\"measurements\":[";
    for(size_t i=0;i<rows.size();++i){if(i)s<<',';s<<rows[i].json();}
    s<<']'<<extra<<'}';std::puts(s.str().c_str());
}
