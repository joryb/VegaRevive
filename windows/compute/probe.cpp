// VegaRevive device-bound Windows numerical collectors.
// Microsoft API references and validation scope are recorded in sources.json.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <dxgi1_4.h>
#include <d3d12.h>
#include <d3dcompiler.h>
#include <directml.h>
#include <bcrypt.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <fstream>
#include <filesystem>
#include <iostream>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using Microsoft::WRL::ComPtr;
constexpr UINT kElements = 64;
constexpr UINT64 kBytes = kElements * sizeof(float);
struct Unavailable : std::runtime_error { using std::runtime_error::runtime_error; };
void require(HRESULT result, const char* action) {
    if (FAILED(result)) {
        std::ostringstream message;
        message << action << " HRESULT=0x" << std::hex << static_cast<UINT>(result);
        throw std::runtime_error(message.str());
    }
}
#define HR(action) require((action), #action)
std::string utf8(const wchar_t* text) {
    const auto size = WideCharToMultiByte(CP_UTF8, 0, text, -1, nullptr, 0, nullptr, nullptr);
    if (!size) throw std::runtime_error("Invalid Windows string");
    std::string value(static_cast<size_t>(size), '\0');
    if (!WideCharToMultiByte(CP_UTF8, 0, text, -1, value.data(), size, nullptr, nullptr))
        throw std::runtime_error("Windows string conversion failed");
    value.pop_back();
    return value;
}
std::string quoted(const std::string& text) {
    std::ostringstream out;
    out << '"';
    for (unsigned char c : text) {
        if (c == '"' || c == '\\') out << '\\' << c;
        else if (c < 0x20) out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << unsigned(c);
        else out << c;
    }
    return out.str() + '"';
}
std::string luid_string(LUID luid) {
    std::ostringstream out;
    out << std::hex << std::setfill('0') << std::setw(8) << static_cast<UINT>(luid.HighPart)
        << ':' << std::setw(8) << luid.LowPart;
    return out.str();
}
std::string budget(IDXGIAdapter1* adapter, DXGI_MEMORY_SEGMENT_GROUP group) {
    ComPtr<IDXGIAdapter3> modern;
    DXGI_QUERY_VIDEO_MEMORY_INFO memory{};
    if (FAILED(adapter->QueryInterface(IID_PPV_ARGS(&modern))) ||
        FAILED(modern->QueryVideoMemoryInfo(0, group, &memory))) return "null";
    std::ostringstream out;
    out << "{\"budget_bytes\":" << memory.Budget << ",\"current_usage_bytes\":" << memory.CurrentUsage
        << ",\"available_reservation_bytes\":" << memory.AvailableForReservation
        << ",\"current_reservation_bytes\":" << memory.CurrentReservation << '}';
    return out.str();
}
std::string adapter_json(IDXGIAdapter1* adapter, int ort_index = -1) {
    DXGI_ADAPTER_DESC1 desc{};
    HR(adapter->GetDesc1(&desc));
    std::ostringstream out;
    out << "{\"name\":" << quoted(utf8(desc.Description)) << ",\"luid\":" << quoted(luid_string(desc.AdapterLuid))
        << ",\"vendor_id\":" << desc.VendorId << ",\"device_id\":" << desc.DeviceId
        << ",\"ort_adapter_index\":" << (ort_index < 0 ? "null" : std::to_string(ort_index))
        << ",\"subsystem_id\":" << desc.SubSysId << ",\"revision\":" << desc.Revision
        << ",\"software_adapter\":" << ((desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) ? "true" : "false")
        << ",\"dedicated_vram_bytes\":" << static_cast<UINT64>(desc.DedicatedVideoMemory)
        << ",\"dedicated_system_bytes\":" << static_cast<UINT64>(desc.DedicatedSystemMemory)
        << ",\"shared_system_bytes\":" << static_cast<UINT64>(desc.SharedSystemMemory)
        << ",\"local_memory\":" << budget(adapter, DXGI_MEMORY_SEGMENT_GROUP_LOCAL)
        << ",\"nonlocal_memory\":" << budget(adapter, DXGI_MEMORY_SEGMENT_GROUP_NON_LOCAL)
        << ",\"gpu_temperature_C\":null,\"power_W\":null,\"gpu_utilization\":null} ";
    return out.str();
}
ComPtr<IDXGIFactory4> factory() {
    ComPtr<IDXGIFactory4> result;
    HR(CreateDXGIFactory1(IID_PPV_ARGS(&result)));
    return result;
}
std::vector<ComPtr<IDXGIAdapter1>> adapters(IDXGIFactory4* source) {
    std::vector<ComPtr<IDXGIAdapter1>> result;
    for (UINT index = 0; index < 64; ++index) {
        ComPtr<IDXGIAdapter1> item;
        const HRESULT status = source->EnumAdapters1(index, &item);
        if (status == DXGI_ERROR_NOT_FOUND) return result;
        HR(status);
        result.push_back(item);
    }
    throw std::runtime_error("DXGI adapter count exceeded bound");
}
int ort_adapter_index(IDXGIFactory4* source, LUID luid) {
    int result = -1;
    for (UINT index = 0; index < 64; ++index) {
        ComPtr<IDXGIAdapter> item;
        const HRESULT status = source->EnumAdapters(index, &item);
        if (status == DXGI_ERROR_NOT_FOUND) return result;
        HR(status);
        DXGI_ADAPTER_DESC desc{};
        HR(item->GetDesc(&desc));
        if (desc.AdapterLuid.HighPart == luid.HighPart && desc.AdapterLuid.LowPart == luid.LowPart) {
            if (result >= 0) throw std::runtime_error("Ambiguous legacy DXGI adapter ordinal");
            result = static_cast<int>(index);
        }
    }
    throw std::runtime_error("Legacy DXGI adapter count exceeded bound");
}
ComPtr<IDXGIAdapter1> select(IDXGIFactory4* source, const std::string& luid, bool fixture) {
    if (fixture) {
        ComPtr<IDXGIAdapter1> warp;
        HR(source->EnumWarpAdapter(IID_PPV_ARGS(&warp)));
        DXGI_ADAPTER_DESC1 desc{};
        HR(warp->GetDesc1(&desc));
        if (!(desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE)) throw std::runtime_error("WARP was not marked software");
        return warp;
    }
    ComPtr<IDXGIAdapter1> selected;
    for (const auto& item : adapters(source)) {
        DXGI_ADAPTER_DESC1 desc{};
        HR(item->GetDesc1(&desc));
        if (luid != luid_string(desc.AdapterLuid)) continue;
        if (selected) throw std::runtime_error("Ambiguous DXGI LUID");
        if ((desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) || desc.VendorId != 0x1002 ||
            (desc.DeviceId != 0x6860 && desc.DeviceId != 0x6861))
            throw std::runtime_error("Requested device is not a hardware MI25/WX9100 reference identity");
        selected = item;
    }
    if (!selected) throw Unavailable("Requested hardware LUID is unavailable");
    return selected;
}

struct Context {
    ComPtr<ID3D12Device> device;
    ComPtr<ID3D12CommandQueue> queue;
    ComPtr<ID3D12CommandAllocator> allocator;
    ComPtr<ID3D12GraphicsCommandList> list;
    ComPtr<ID3D12Fence> fence;
    HANDLE event = nullptr;
    UINT64 sequence = 0;
    explicit Context(IDXGIAdapter1* adapter) {
        const HRESULT result = D3D12CreateDevice(adapter, D3D_FEATURE_LEVEL_11_0, IID_PPV_ARGS(&device));
        if (result == DXGI_ERROR_UNSUPPORTED) throw Unavailable("Requested adapter does not support D3D12");
        HR(result);
        D3D12_COMMAND_QUEUE_DESC desc{};
        desc.Type = D3D12_COMMAND_LIST_TYPE_DIRECT;
        HR(device->CreateCommandQueue(&desc, IID_PPV_ARGS(&queue)));
        HR(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT, IID_PPV_ARGS(&allocator)));
        HR(device->CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, allocator.Get(), nullptr, IID_PPV_ARGS(&list)));
        HR(device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&fence)));
        event = CreateEventW(nullptr, FALSE, FALSE, nullptr);
        if (!event) throw std::runtime_error("Fence event creation failed");
    }
    ~Context() { if (event) CloseHandle(event); }
    void submit() {
        HR(list->Close());
        ID3D12CommandList* commands[] = {list.Get()};
        queue->ExecuteCommandLists(1, commands);
        HR(queue->Signal(fence.Get(), ++sequence));
        if (fence->GetCompletedValue() < sequence) {
            HR(fence->SetEventOnCompletion(sequence, event));
            if (WaitForSingleObject(event, 10000) != WAIT_OBJECT_0) {
                HR(device->GetDeviceRemovedReason());
                throw std::runtime_error("D3D12 execution fence timed out");
            }
        }
        HR(device->GetDeviceRemovedReason());
        HR(allocator->Reset());
        HR(list->Reset(allocator.Get(), nullptr));
    }
    ComPtr<ID3D12Resource> buffer(UINT64 bytes, D3D12_HEAP_TYPE type, D3D12_RESOURCE_STATES state) {
        if (!bytes || bytes > 64*1024*1024) throw std::runtime_error("Buffer allocation exceeds bound");
        D3D12_HEAP_PROPERTIES heap{};
        heap.Type = type;
        D3D12_RESOURCE_DESC desc{};
        desc.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER;
        desc.Width = bytes;
        desc.Height = 1;
        desc.DepthOrArraySize = 1;
        desc.MipLevels = 1;
        desc.SampleDesc.Count = 1;
        desc.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
        desc.Flags = type == D3D12_HEAP_TYPE_DEFAULT ? D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS : D3D12_RESOURCE_FLAG_NONE;
        ComPtr<ID3D12Resource> value;
        HR(device->CreateCommittedResource(&heap, D3D12_HEAP_FLAG_NONE, &desc, state, nullptr, IID_PPV_ARGS(&value)));
        return value;
    }
    void transition(ID3D12Resource* value, D3D12_RESOURCE_STATES before, D3D12_RESOURCE_STATES after) {
        D3D12_RESOURCE_BARRIER barrier{};
        barrier.Type = D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
        barrier.Transition.pResource = value;
        barrier.Transition.Subresource = D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;
        barrier.Transition.StateBefore = before;
        barrier.Transition.StateAfter = after;
        list->ResourceBarrier(1, &barrier);
    }
    void uav() {
        D3D12_RESOURCE_BARRIER barrier{};
        barrier.Type = D3D12_RESOURCE_BARRIER_TYPE_UAV;
        list->ResourceBarrier(1, &barrier);
    }
};
void verify(Context& context, ID3D12Resource* output, ID3D12Resource* readback) {
    context.transition(output, D3D12_RESOURCE_STATE_UNORDERED_ACCESS, D3D12_RESOURCE_STATE_COPY_SOURCE);
    context.list->CopyBufferRegion(readback, 0, output, 0, kBytes);
    context.transition(output, D3D12_RESOURCE_STATE_COPY_SOURCE, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    context.submit();
    D3D12_RANGE range{0, static_cast<SIZE_T>(kBytes)};
    float* values = nullptr;
    HR(readback->Map(0, &range, reinterpret_cast<void**>(&values)));
    bool correct = true;
    for (UINT i = 0; i < kElements; ++i)
        if (!std::isfinite(values[i]) || values[i] != static_cast<float>(i*2+1)) correct = false;
    D3D12_RANGE no_write{0,0};
    readback->Unmap(0, &no_write);
    if (!correct) throw std::runtime_error("Numerical output mismatch");
}
void hlsl(Context& context, unsigned repeats, std::vector<double>& times) {
    constexpr const char* source = "RWStructuredBuffer<float> outv : register(u0); [numthreads(64,1,1)] void main(uint3 id:SV_DispatchThreadID) { outv[id.x]=(float)id.x*2.0f+1.0f; }";
    ComPtr<ID3DBlob> code, diagnostics;
    const HRESULT compile = D3DCompile(source, strlen(source), "VegaRevive-fixed-workload", nullptr, nullptr,
                                     "main", "cs_5_0", D3DCOMPILE_ENABLE_STRICTNESS, 0, &code, &diagnostics);
    if (FAILED(compile)) throw std::runtime_error(diagnostics ? std::string(static_cast<const char*>(diagnostics->GetBufferPointer()), diagnostics->GetBufferSize()) : "HLSL compile failed");
    D3D12_ROOT_PARAMETER root{};
    root.ParameterType = D3D12_ROOT_PARAMETER_TYPE_UAV;
    root.Descriptor.ShaderRegister = 0;
    root.ShaderVisibility = D3D12_SHADER_VISIBILITY_ALL;
    D3D12_ROOT_SIGNATURE_DESC desc{};
    desc.NumParameters = 1;
    desc.pParameters = &root;
    ComPtr<ID3DBlob> serialized;
    HR(D3D12SerializeRootSignature(&desc, D3D_ROOT_SIGNATURE_VERSION_1, &serialized, &diagnostics));
    ComPtr<ID3D12RootSignature> signature;
    HR(context.device->CreateRootSignature(0, serialized->GetBufferPointer(), serialized->GetBufferSize(), IID_PPV_ARGS(&signature)));
    D3D12_COMPUTE_PIPELINE_STATE_DESC pipeline_desc{};
    pipeline_desc.pRootSignature = signature.Get();
    pipeline_desc.CS = {code->GetBufferPointer(), code->GetBufferSize()};
    ComPtr<ID3D12PipelineState> pipeline;
    HR(context.device->CreateComputePipelineState(&pipeline_desc, IID_PPV_ARGS(&pipeline)));
    auto output = context.buffer(kBytes, D3D12_HEAP_TYPE_DEFAULT, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    auto readback = context.buffer(kBytes, D3D12_HEAP_TYPE_READBACK, D3D12_RESOURCE_STATE_COPY_DEST);
    for (unsigned pass = 0; pass <= repeats; ++pass) {
        const auto start = std::chrono::steady_clock::now();
        context.list->SetPipelineState(pipeline.Get());
        context.list->SetComputeRootSignature(signature.Get());
        context.list->SetComputeRootUnorderedAccessView(0, output->GetGPUVirtualAddress());
        context.list->Dispatch(1,1,1);
        verify(context, output.Get(), readback.Get());
        const double elapsed = std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
        if (!std::isfinite(elapsed) || elapsed <= 0) throw std::runtime_error("Invalid timing sample");
        if (pass) times.push_back(elapsed);
    }
}

struct Library {
    HMODULE value = nullptr;
    ~Library() { if (value) FreeLibrary(value); }
};
std::wstring wide(const std::string& text) {
    const int size = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text.data(), static_cast<int>(text.size()), nullptr, 0);
    if (!size) throw std::runtime_error("Invalid UTF-8 path");
    std::wstring result(static_cast<size_t>(size), L'\0');
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text.data(), static_cast<int>(text.size()), result.data(), size))
        throw std::runtime_error("Runtime path conversion failed");
    return result;
}
void verify_runtime(const std::wstring& path, const std::string& expected) {
    std::ifstream input(std::filesystem::path(path), std::ios::binary | std::ios::ate);
    const auto size = input.tellg();
    if (size <= 0 || size > 64*1024*1024) throw std::runtime_error("Runtime DLL has invalid size");
    std::vector<BYTE> bytes(static_cast<size_t>(size));
    input.seekg(0);
    if (!input.read(reinterpret_cast<char*>(bytes.data()), size)) throw std::runtime_error("Runtime DLL read failed");
    BCRYPT_ALG_HANDLE algorithm = nullptr;
    if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM, nullptr, 0) != 0)
        throw std::runtime_error("SHA-256 provider unavailable");
    std::array<BYTE,32> digest{};
    const auto status = BCryptHash(algorithm, nullptr, 0, bytes.data(), static_cast<ULONG>(bytes.size()), digest.data(), static_cast<ULONG>(digest.size()));
    BCryptCloseAlgorithmProvider(algorithm, 0);
    if (status != 0) throw std::runtime_error("Runtime SHA-256 calculation failed");
    std::ostringstream out;
    for (BYTE value : digest) out << std::hex << std::setfill('0') << std::setw(2) << static_cast<unsigned>(value);
    if (out.str() != expected) throw std::runtime_error("Runtime DLL digest mismatch");
}
void directml(Context& context, unsigned repeats, std::vector<double>& times,
              const std::string& runtime_path, const std::string& expected_runtime) {
    Library runtime;
    if (runtime_path.empty()) {
        runtime.value = LoadLibraryExW(L"DirectML.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    } else {
        if (!std::regex_match(runtime_path, std::regex("[A-Za-z]:[\\\\/].+")))
            throw std::runtime_error("Runtime DLL needs an absolute local drive path");
        const auto path = wide(runtime_path);
        verify_runtime(path, expected_runtime);
        runtime.value = LoadLibraryExW(path.c_str(), nullptr, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    }
    if (!runtime.value) throw Unavailable("System DirectML runtime is unavailable");
    using Create = HRESULT(WINAPI*)(ID3D12Device*, DML_CREATE_DEVICE_FLAGS, REFIID, void**);
    auto create = reinterpret_cast<Create>(GetProcAddress(runtime.value, "DMLCreateDevice"));
    if (!create) throw Unavailable("DMLCreateDevice export is unavailable");
    ComPtr<IDMLDevice> device;
    HR(create(context.device.Get(), DML_CREATE_DEVICE_FLAG_NONE, IID_PPV_ARGS(&device)));
    const UINT dimensions[] = {1,1,1,kElements};
    DML_BUFFER_TENSOR_DESC buffer_desc{};
    buffer_desc.DataType = DML_TENSOR_DATA_TYPE_FLOAT32;
    buffer_desc.DimensionCount = 4;
    buffer_desc.Sizes = dimensions;
    buffer_desc.TotalTensorSizeInBytes = kBytes;
    DML_TENSOR_DESC tensor{DML_TENSOR_TYPE_BUFFER, &buffer_desc};
    DML_ELEMENT_WISE_ADD_OPERATOR_DESC add{};
    add.ATensor = &tensor;
    add.BTensor = &tensor;
    add.OutputTensor = &tensor;
    DML_OPERATOR_DESC desc{DML_OPERATOR_ELEMENT_WISE_ADD, &add};
    ComPtr<IDMLOperator> operation;
    HR(device->CreateOperator(&desc, IID_PPV_ARGS(&operation)));
    ComPtr<IDMLCompiledOperator> compiled;
    HR(device->CompileOperator(operation.Get(), DML_EXECUTION_FLAG_NONE, IID_PPV_ARGS(&compiled)));
    IDMLCompiledOperator* operators[] = {compiled.Get()};
    ComPtr<IDMLOperatorInitializer> initializer;
    HR(device->CreateOperatorInitializer(1, operators, IID_PPV_ARGS(&initializer)));
    const auto init_properties = initializer->GetBindingProperties();
    const auto execute_properties = compiled->GetBindingProperties();
    const UINT descriptors = std::max(1u, std::max(init_properties.RequiredDescriptorCount, execute_properties.RequiredDescriptorCount));
    D3D12_DESCRIPTOR_HEAP_DESC heap_desc{};
    heap_desc.Type = D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;
    heap_desc.NumDescriptors = descriptors;
    heap_desc.Flags = D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
    ComPtr<ID3D12DescriptorHeap> heap;
    HR(context.device->CreateDescriptorHeap(&heap_desc, IID_PPV_ARGS(&heap)));
    DML_BINDING_TABLE_DESC binding_desc{initializer.Get(), heap->GetCPUDescriptorHandleForHeapStart(),
                                      heap->GetGPUDescriptorHandleForHeapStart(), descriptors};
    ComPtr<IDMLBindingTable> bindings;
    HR(device->CreateBindingTable(&binding_desc, IID_PPV_ARGS(&bindings)));
    ComPtr<IDMLCommandRecorder> recorder;
    HR(device->CreateCommandRecorder(IID_PPV_ARGS(&recorder)));
    const UINT64 temporary_size = std::max(init_properties.TemporaryResourceSize, execute_properties.TemporaryResourceSize);
    ComPtr<ID3D12Resource> temporary, persistent;
    DML_BUFFER_BINDING temporary_buffer{}, persistent_buffer{};
    DML_BINDING_DESC temporary_binding{DML_BINDING_TYPE_BUFFER, &temporary_buffer};
    DML_BINDING_DESC persistent_binding{DML_BINDING_TYPE_BUFFER, &persistent_buffer};
    if (temporary_size) {
        temporary = context.buffer(temporary_size, D3D12_HEAP_TYPE_DEFAULT, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
        temporary_buffer = {temporary.Get(), 0, temporary_size};
        if (init_properties.TemporaryResourceSize) bindings->BindTemporaryResource(&temporary_binding);
    }
    if (execute_properties.PersistentResourceSize) {
        persistent = context.buffer(execute_properties.PersistentResourceSize, D3D12_HEAP_TYPE_DEFAULT, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
        persistent_buffer = {persistent.Get(), 0, execute_properties.PersistentResourceSize};
        bindings->BindOutputs(1, &persistent_binding);
    }
    ID3D12DescriptorHeap* heaps[] = {heap.Get()};
    context.list->SetDescriptorHeaps(1, heaps);
    recorder->RecordDispatch(context.list.Get(), initializer.Get(), bindings.Get());
    context.uav();
    context.submit();
    binding_desc.Dispatchable = compiled.Get();
    HR(bindings->Reset(&binding_desc));
    if (execute_properties.TemporaryResourceSize) bindings->BindTemporaryResource(&temporary_binding);
    if (persistent) bindings->BindPersistentResource(&persistent_binding);
    auto first = context.buffer(kBytes, D3D12_HEAP_TYPE_DEFAULT, D3D12_RESOURCE_STATE_COPY_DEST);
    auto second = context.buffer(kBytes, D3D12_HEAP_TYPE_DEFAULT, D3D12_RESOURCE_STATE_COPY_DEST);
    auto upload = context.buffer(2*kBytes, D3D12_HEAP_TYPE_UPLOAD, D3D12_RESOURCE_STATE_GENERIC_READ);
    auto output = context.buffer(kBytes, D3D12_HEAP_TYPE_DEFAULT, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    auto readback = context.buffer(kBytes, D3D12_HEAP_TYPE_READBACK, D3D12_RESOURCE_STATE_COPY_DEST);
    float* input = nullptr;
    D3D12_RANGE no_read{0,0};
    HR(upload->Map(0, &no_read, reinterpret_cast<void**>(&input)));
    for (UINT i = 0; i < kElements; ++i) { input[i] = static_cast<float>(i+1); input[kElements+i] = static_cast<float>(i); }
    D3D12_RANGE written{0, static_cast<SIZE_T>(2*kBytes)};
    upload->Unmap(0, &written);
    context.list->CopyBufferRegion(first.Get(),0,upload.Get(),0,kBytes);
    context.list->CopyBufferRegion(second.Get(),0,upload.Get(),kBytes,kBytes);
    context.transition(first.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    context.transition(second.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    context.submit();
    DML_BUFFER_BINDING input_buffers[] = {{first.Get(),0,kBytes},{second.Get(),0,kBytes}};
    DML_BINDING_DESC input_bindings[] = {{DML_BINDING_TYPE_BUFFER,&input_buffers[0]}, {DML_BINDING_TYPE_BUFFER,&input_buffers[1]}};
    DML_BUFFER_BINDING output_buffer{output.Get(),0,kBytes};
    DML_BINDING_DESC output_binding{DML_BINDING_TYPE_BUFFER,&output_buffer};
    bindings->BindInputs(2,input_bindings);
    bindings->BindOutputs(1,&output_binding);
    for (unsigned pass = 0; pass <= repeats; ++pass) {
        const auto start = std::chrono::steady_clock::now();
        context.list->SetDescriptorHeaps(1,heaps);
        recorder->RecordDispatch(context.list.Get(),compiled.Get(),bindings.Get());
        context.uav();
        verify(context,output.Get(),readback.Get());
        const double elapsed = std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
        if (!std::isfinite(elapsed) || elapsed <= 0) throw std::runtime_error("Invalid timing sample");
        if (pass) times.push_back(elapsed);
    }
}

int wmain(int argc, wchar_t** wide_argv) try {
    std::vector<std::string> utf8_args;
    for (int i = 0; i < argc; ++i) utf8_args.push_back(utf8(wide_argv[i]));
    std::vector<const char*> argv;
    for (const auto& arg : utf8_args) argv.push_back(arg.c_str());
    if (argc < 2) throw std::runtime_error("Expected inventory, d3d12 or directml command");
    const std::string command = argv[1];
    if (command != "inventory" && command != "d3d12" && command != "directml") throw std::runtime_error("Unknown collector");
    bool fixture = false;
    std::string luid, runtime_path, expected_runtime;
    unsigned repeats = 3;
    bool repeats_selected = false;
    for (int index = 2; index < argc; ++index) {
        const std::string arg = argv[index];
        if (arg == "--software-fixture" && !fixture) fixture = true;
        else if (arg == "--luid" && index+1 < argc && luid.empty()) luid = argv[++index];
        else if (arg == "--directml-runtime" && index+1 < argc && runtime_path.empty()) runtime_path = argv[++index];
        else if (arg == "--runtime-sha256" && index+1 < argc && expected_runtime.empty()) expected_runtime = argv[++index];
        else if (arg == "--repeats" && index+1 < argc && !repeats_selected) {
            repeats_selected = true;
            const std::string value = argv[++index];
            if (!std::regex_match(value,std::regex("[1-9]|10"))) throw std::runtime_error("Repeats must be 1 to 10");
            repeats = static_cast<unsigned>(std::stoul(value));
        } else throw std::runtime_error("Unknown, duplicate or incomplete option");
    }
    if ((!runtime_path.empty() || !expected_runtime.empty()) && (command != "directml" || runtime_path.empty() ||
            !std::regex_match(expected_runtime,std::regex("[0-9a-f]{64}"))))
        throw std::runtime_error("Explicit DirectML runtime requires its exact SHA-256");
    auto source = factory();
    if (command == "inventory") {
        if (fixture || !luid.empty() || argc != 2) throw std::runtime_error("Inventory takes no selection options");
        std::cout << "{\"schema\":1,\"status\":\"PASS\",\"scope\":\"dxgi_read_only_inventory\",\"hardware_certification\":\"NOT_RUN\",\"adapters\":[";
        bool comma = false;
        for (const auto& item : adapters(source.Get())) {
            if (comma) std::cout << ',';
            DXGI_ADAPTER_DESC1 desc{};
            HR(item->GetDesc1(&desc));
            std::cout << adapter_json(item.Get(), ort_adapter_index(source.Get(), desc.AdapterLuid));
            comma = true;
        }
        std::cout << "]}\n";
        return 0;
    }
    if (fixture == !luid.empty() || (!fixture && !std::regex_match(luid,std::regex("[0-9a-f]{8}:[0-9a-f]{8}"))))
        throw std::runtime_error("Specify exactly one canonical LUID or explicit --software-fixture");
    auto adapter = select(source.Get(),luid,fixture);
    Context context(adapter.Get());
    std::vector<double> times;
    if (command == "d3d12") hlsl(context,repeats,times);
    else directml(context,repeats,times,runtime_path,expected_runtime);
    std::cout << "{\"schema\":1,\"status\":\"PASS\",\"backend\":" << quoted(command)
              << ",\"scope\":" << quoted(fixture ? "software_fixture" : "physical_gpu")
              << ",\"evidence_class\":" << quoted(fixture ? "CPU_NUMERICAL_PASS" : "GPU_NUMERICAL_PASS")
              << ",\"hardware_certification\":\"NOT_RUN\",\"cpu_fallback\":" << (fixture ? "true" : "false")
              << ",\"checked_elements_per_dispatch\":" << kElements << ",\"warmup_dispatches\":1"
              << ",\"precision\":\"FP32\",\"timing_scope\":\"host_dispatch_copy_readback_wait\",\"repeated_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) { if (i) std::cout << ','; std::cout << std::setprecision(10) << times[i]; }
    std::cout << "],\"adapter\":" << adapter_json(adapter.Get()) << "}\n";
    return 0;
} catch (const Unavailable& error) {
    std::cout << "{\"status\":\"BLOCKED\",\"hardware_certification\":\"NOT_RUN\",\"error\":" << quoted(error.what()) << "}\n";
    return 2;
} catch (const std::exception& error) {
    std::cout << "{\"status\":\"FAIL\",\"hardware_certification\":\"NOT_RUN\",\"error\":" << quoted(error.what()) << "}\n";
    return 1;
}
