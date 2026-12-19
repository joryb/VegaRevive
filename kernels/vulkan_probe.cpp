#include <vulkan/vulkan.h>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>

void check(VkResult result, const char* action) {
    if (result != VK_SUCCESS) throw std::runtime_error(std::string(action) + ": " + std::to_string(result));
}
#define VK_CHECK(action) check((action), #action)

struct Resources {
    VkInstance instance{};
    VkDevice device{};
    VkBuffer buffer{};
    VkDeviceMemory memory{};
    VkDescriptorSetLayout descriptor_layout{};
    VkDescriptorPool descriptor_pool{};
    VkPipelineLayout pipeline_layout{};
    VkShaderModule shader{};
    VkPipeline pipeline{};
    VkCommandPool command_pool{};
    ~Resources() {
        if (device) {
            vkDeviceWaitIdle(device);
            if (command_pool) vkDestroyCommandPool(device, command_pool, nullptr);
            if (pipeline) vkDestroyPipeline(device, pipeline, nullptr);
            if (shader) vkDestroyShaderModule(device, shader, nullptr);
            if (pipeline_layout) vkDestroyPipelineLayout(device, pipeline_layout, nullptr);
            if (descriptor_pool) vkDestroyDescriptorPool(device, descriptor_pool, nullptr);
            if (descriptor_layout) vkDestroyDescriptorSetLayout(device, descriptor_layout, nullptr);
            if (buffer) vkDestroyBuffer(device, buffer, nullptr);
            if (memory) vkFreeMemory(device, memory, nullptr);
            vkDestroyDevice(device, nullptr);
        }
        if (instance) vkDestroyInstance(instance, nullptr);
    }
};

constexpr bool supported_device(uint32_t vendor, uint32_t device) {
#ifdef VEGAREVIVE_GFX902_SMOKE
    return vendor == 0x1002 && device == 0x15dd;
#else
    return vendor == 0x1002 && (device == 0x6860 || device == 0x6861);
#endif
}

bool matches(VkPhysicalDevice gpu, bool fixture, const std::array<unsigned, 4>& bdf) {
    VkPhysicalDeviceProperties properties{};
    vkGetPhysicalDeviceProperties(gpu, &properties);
    if (fixture) return properties.deviceType == VK_PHYSICAL_DEVICE_TYPE_CPU;
    if (!supported_device(properties.vendorID, properties.deviceID)) return false;
    uint32_t count = 0;
    VK_CHECK(vkEnumerateDeviceExtensionProperties(gpu, nullptr, &count, nullptr));
    std::vector<VkExtensionProperties> extensions(count);
    VK_CHECK(vkEnumerateDeviceExtensionProperties(gpu, nullptr, &count, extensions.data()));
    for (const auto& item : extensions) {
        if (std::strcmp(item.extensionName, VK_EXT_PCI_BUS_INFO_EXTENSION_NAME) != 0) continue;
        VkPhysicalDevicePCIBusInfoPropertiesEXT pci{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PCI_BUS_INFO_PROPERTIES_EXT};
        VkPhysicalDeviceProperties2 info{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, &pci};
        vkGetPhysicalDeviceProperties2(gpu, &info);
        return bdf == std::array<unsigned, 4>{pci.pciDomain, pci.pciBus, pci.pciDevice, pci.pciFunction};
    }
    return false;
}

int main(int argc, char** argv) try {
    // Check the compiled device filter without creating a Vulkan instance.
    if (argc == 2 && std::strcmp(argv[1], "--check-mi25-target") == 0) {
        return supported_device(0x1002, 0x6860) && supported_device(0x1002, 0x6861)
            && !supported_device(0x1002, 0x15dd) && !supported_device(0x10de, 0x6860) ? 0 : 1;
    }
    if (argc != 3 && argc != 4) throw std::runtime_error("expected shader SPIR-V, BDF or --cpu-fixture, and optional timed repeats");
    int repeats = 0;
    if (argc == 4) {
        char* end = nullptr;
        const long parsed = std::strtol(argv[3], &end, 10);
        if (!*argv[3] || *end || parsed < 3 || parsed > 50) throw std::runtime_error("timed repeats must be 3 to 50");
        repeats = static_cast<int>(parsed);
    }
    bool fixture = std::string(argv[2]) == "--cpu-fixture";
    std::array<unsigned, 4> bdf{};
    int consumed = 0;
    if (!fixture && (std::sscanf(argv[2], "%4x:%2x:%2x.%1x%n", &bdf[0], &bdf[1], &bdf[2], &bdf[3],
                                &consumed) != 4 || argv[2][consumed] != '\0' ||
                     bdf[2] > 31 || bdf[3] > 7)) {
        throw std::runtime_error("invalid PCI address");
    }
    Resources r;
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.apiVersion = VK_API_VERSION_1_1;
    VkInstanceCreateInfo instance{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    instance.pApplicationInfo = &app;
    VK_CHECK(vkCreateInstance(&instance, nullptr, &r.instance));

    uint32_t count = 0;
    VK_CHECK(vkEnumeratePhysicalDevices(r.instance, &count, nullptr));
    std::vector<VkPhysicalDevice> devices(count);
    if (count) VK_CHECK(vkEnumeratePhysicalDevices(r.instance, &count, devices.data()));
    VkPhysicalDevice physical{};
    unsigned matched = 0;
    for (auto gpu : devices) if (matches(gpu, fixture, bdf)) { physical = gpu; ++matched; }
    if (matched > 1) throw std::runtime_error("ambiguous Vulkan device identity");
    if (!physical) {
        std::puts("{\"status\":\"BLOCKED\",\"reason\":\"matching Vulkan device not found\"}");
        return 2;
    }
    uint32_t queues = 0;
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &queues, nullptr);
    std::vector<VkQueueFamilyProperties> families(queues);
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &queues, families.data());
    uint32_t family = 0;
    while (family < queues && !(families[family].queueFlags & VK_QUEUE_COMPUTE_BIT)) ++family;
    if (family == queues) throw std::runtime_error("compute queue unavailable");
    const float priority = 1;
    VkDeviceQueueCreateInfo q{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    q.queueFamilyIndex = family;
    q.queueCount = 1;
    q.pQueuePriorities = &priority;
    VkDeviceCreateInfo logical{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
    logical.queueCreateInfoCount = 1;
    logical.pQueueCreateInfos = &q;
    VK_CHECK(vkCreateDevice(physical, &logical, nullptr, &r.device));
    VkQueue queue{};
    vkGetDeviceQueue(r.device, family, 0, &queue);

    constexpr VkDeviceSize bytes = 64 * sizeof(float);
    VkBufferCreateInfo buffer{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    buffer.size = bytes;
    buffer.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;
    VK_CHECK(vkCreateBuffer(r.device, &buffer, nullptr, &r.buffer));
    VkMemoryRequirements requirements{};
    vkGetBufferMemoryRequirements(r.device, r.buffer, &requirements);
    VkPhysicalDeviceMemoryProperties properties{};
    vkGetPhysicalDeviceMemoryProperties(physical, &properties);
    uint32_t memory_type = 0;
    constexpr auto coherent_host = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    while (memory_type < properties.memoryTypeCount &&
           (!(requirements.memoryTypeBits & (1u << memory_type)) ||
            (properties.memoryTypes[memory_type].propertyFlags & coherent_host) != coherent_host)) ++memory_type;
    if (memory_type == properties.memoryTypeCount) throw std::runtime_error("coherent host-visible memory unavailable");
    VkMemoryAllocateInfo allocate{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
    allocate.allocationSize = requirements.size;
    allocate.memoryTypeIndex = memory_type;
    VK_CHECK(vkAllocateMemory(r.device, &allocate, nullptr, &r.memory));
    VK_CHECK(vkBindBufferMemory(r.device, r.buffer, r.memory, 0));

    VkDescriptorSetLayoutBinding binding{0, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr};
    VkDescriptorSetLayoutCreateInfo descriptors{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
    descriptors.bindingCount = 1;
    descriptors.pBindings = &binding;
    VK_CHECK(vkCreateDescriptorSetLayout(r.device, &descriptors, nullptr, &r.descriptor_layout));
    VkDescriptorPoolSize descriptor_size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1};
    VkDescriptorPoolCreateInfo pool{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};
    pool.maxSets = 1;
    pool.poolSizeCount = 1;
    pool.pPoolSizes = &descriptor_size;
    VK_CHECK(vkCreateDescriptorPool(r.device, &pool, nullptr, &r.descriptor_pool));
    VkDescriptorSetAllocateInfo set_info{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
    set_info.descriptorPool = r.descriptor_pool;
    set_info.descriptorSetCount = 1;
    set_info.pSetLayouts = &r.descriptor_layout;
    VkDescriptorSet set{};
    VK_CHECK(vkAllocateDescriptorSets(r.device, &set_info, &set));
    VkDescriptorBufferInfo buffer_info{r.buffer, 0, bytes};
    VkWriteDescriptorSet bind{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};
    bind.dstSet = set;
    bind.descriptorCount = 1;
    bind.descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;
    bind.pBufferInfo = &buffer_info;
    vkUpdateDescriptorSets(r.device, 1, &bind, 0, nullptr);

    VkPipelineLayoutCreateInfo layout{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
    layout.setLayoutCount = 1;
    layout.pSetLayouts = &r.descriptor_layout;
    VK_CHECK(vkCreatePipelineLayout(r.device, &layout, nullptr, &r.pipeline_layout));
    std::ifstream bin(argv[1], std::ios::binary | std::ios::ate);
    auto size = bin.tellg();
    if (size <= 0 || size % 4 || size > 1024*1024) throw std::runtime_error("invalid SPIR-V");
    std::vector<uint32_t> code(static_cast<size_t>(size) / 4);
    bin.seekg(0);
    if (!bin.read(reinterpret_cast<char*>(code.data()), size)) throw std::runtime_error("could not read SPIR-V");
    VkShaderModuleCreateInfo shader{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
    shader.codeSize = static_cast<size_t>(size);
    shader.pCode = code.data();
    VK_CHECK(vkCreateShaderModule(r.device, &shader, nullptr, &r.shader));
    VkComputePipelineCreateInfo pipeline{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};
    pipeline.layout = r.pipeline_layout;
    pipeline.stage = {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, nullptr, 0,
                      VK_SHADER_STAGE_COMPUTE_BIT, r.shader, "main", nullptr};
    VK_CHECK(vkCreateComputePipelines(r.device, {}, 1, &pipeline, nullptr, &r.pipeline));

    VkCommandPoolCreateInfo command_pool{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
    command_pool.queueFamilyIndex = family;
    VK_CHECK(vkCreateCommandPool(r.device, &command_pool, nullptr, &r.command_pool));
    VkCommandBufferAllocateInfo commands{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    commands.commandPool = r.command_pool;
    commands.commandBufferCount = 1;
    VkCommandBuffer cmd{};
    VK_CHECK(vkAllocateCommandBuffers(r.device, &commands, &cmd));
    VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    VK_CHECK(vkBeginCommandBuffer(cmd, &begin));
    VkMemoryBarrier host_written{VK_STRUCTURE_TYPE_MEMORY_BARRIER, nullptr, VK_ACCESS_HOST_WRITE_BIT, VK_ACCESS_SHADER_WRITE_BIT};
    vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_HOST_BIT, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                         0, 1, &host_written, 0, nullptr, 0, nullptr);
    vkCmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, r.pipeline);
    vkCmdBindDescriptorSets(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, r.pipeline_layout, 0, 1, &set, 0, nullptr);
    vkCmdDispatch(cmd, 1, 1, 1);
    VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER, nullptr, VK_ACCESS_SHADER_WRITE_BIT, VK_ACCESS_HOST_READ_BIT};
    vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_PIPELINE_STAGE_HOST_BIT,
                         0, 1, &barrier, 0, nullptr, 0, nullptr);
    VK_CHECK(vkEndCommandBuffer(cmd));
    VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
    submit.commandBufferCount = 1;
    submit.pCommandBuffers = &cmd;
    std::vector<double> seconds;
    const int runs = repeats ? repeats + 1 : 1;
    for (int trial = 0; trial < runs; ++trial) {
        void* mapped{};
        VK_CHECK(vkMapMemory(r.device, r.memory, 0, bytes, 0, &mapped));
        std::memset(mapped, 0xcd, bytes);
        vkUnmapMemory(r.device, r.memory);
        const auto start = std::chrono::steady_clock::now();
        VK_CHECK(vkQueueSubmit(queue, 1, &submit, {}));
        VK_CHECK(vkQueueWaitIdle(queue));
        const double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
        VK_CHECK(vkMapMemory(r.device, r.memory, 0, bytes, 0, &mapped));
        std::array<float, 64> values{};
        std::memcpy(values.data(), mapped, bytes);
        vkUnmapMemory(r.device, r.memory);
        for (unsigned i = 0; i < values.size(); ++i) {
            if (values[i] != float(i) * 2 + 1) throw std::runtime_error("numerical mismatch at " + std::to_string(i));
        }
        if (!std::isfinite(elapsed) || elapsed <= 0) throw std::runtime_error("invalid Vulkan host duration");
        if (repeats && trial) seconds.push_back(elapsed);
    }
    if (repeats) {
        std::printf("{\"status\":\"PASS\",\"backend\":\"%s\",\"scope\":\"%s\","
                    "\"operation\":\"fixed_fp32_dispatch\",\"checked_elements_per_trial\":64,"
                    "\"timing\":\"submit_and_wait_host_monotonic\",\"gpu_timestamp_measurement\":\"NOT_RUN\","
                    "\"hardware_certification\":\"NOT_RUN\",\"warmup_trials_excluded\":1,\"bdf\":%s,\"seconds\":[",
                    fixture ? "vulkan-cpu-fixture" : "vulkan-amd-explicit-pci",
                    fixture ? "CPU_FIXTURE_EXECUTION" : "GPU_BENCHMARK_PASS",
                    fixture ? "null" : (std::string("\"")+argv[2]+"\"").c_str());
        for (size_t i = 0; i < seconds.size(); ++i) std::printf("%s%.12g", i ? "," : "", seconds[i]);
        std::puts("]}");
    } else if (fixture) {
        std::puts("{\"status\":\"PASS\",\"backend\":\"vulkan-cpu-fixture\",\"checked_elements\":64}");
    } else {
        std::printf("{\"status\":\"PASS\",\"backend\":\"vulkan-amd-explicit-pci\","
                    "\"checked_elements\":64,\"architecture\":\"%s\",\"hardware_certification\":\"NOT_RUN\",\"bdf\":\"%04x:%02x:%02x.%x\"}\n",
#ifdef VEGAREVIVE_GFX902_SMOKE
                    "gfx902",
#else
                    "gfx900",
#endif
                    bdf[0], bdf[1], bdf[2], bdf[3]);
    }
    return 0;
} catch (const std::exception& error) {
    std::fprintf(stderr, "FAIL: %s\n", error.what());
    return 1;
}
