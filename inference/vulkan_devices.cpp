// Link this helper to the same ggml build as llama-server; enumerate native PCI-bound compute devices.
#include <ggml-backend.h>
#include <cstdio>
#include <cstring>

int main() {
    ggml_backend_load_all();
    for (size_t i = 0; i < ggml_backend_dev_count(); ++i) {
        auto device = ggml_backend_dev_get(i);
        const char* backend=ggml_backend_reg_name(ggml_backend_dev_backend_reg(device));
        if (std::strcmp(backend,"Vulkan") && std::strcmp(backend,"ROCm")) {
            continue;
        }
        ggml_backend_dev_props props{};
        ggml_backend_dev_get_props(device, &props);
        std::printf("%s\t%s\t%zu\t%zu\n", props.name, props.device_id ? props.device_id : "-",
                    props.memory_free, props.memory_total);
    }
}
