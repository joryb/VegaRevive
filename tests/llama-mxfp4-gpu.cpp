// Link to the pinned llama.cpp ggml libraries and pass a native HIP module.
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <vector>

int main(int argc, char ** argv) {
    if (argc != 3 || !ggml_backend_load(argv[1])) {
        std::fprintf(stderr, "usage: %s HIP_MODULE EXACT_DEVICE_NAME\n", argv[0]);
        return 2;
    }
    auto device = ggml_backend_dev_by_name(argv[2]);
    if (!device || ggml_backend_dev_type(device) != GGML_BACKEND_DEVICE_TYPE_GPU) {
        std::fprintf(stderr, "requested native GPU unavailable\n");
        return 2;
    }
    auto backend = ggml_backend_dev_init(device, nullptr);
    if (!backend) return 2;

    constexpr int k = 512;
    constexpr int rows = 64;
    auto traits = ggml_get_type_traits(GGML_TYPE_MXFP4);
    if (traits->blck_size != 32 || traits->type_size != 17 || !traits->to_float) return 2;
    int failures = 0;
    double max_error = 0;
    for (int columns : {1, 3, 8}) {
        auto ctx = ggml_init({1024 * 1024, nullptr, true});
        auto weights = ggml_new_tensor_2d(ctx, GGML_TYPE_MXFP4, k, rows);
        auto input = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, k, columns);
        auto output = ggml_mul_mat(ctx, weights, input);
        auto graph = ggml_new_graph(ctx);
        ggml_build_forward_expand(graph, output);
        auto buffer = ggml_backend_alloc_ctx_tensors(ctx, backend);
        if (!buffer) return 2;

        std::vector<uint8_t> packed(ggml_nbytes(weights));
        for (size_t block = 0; block < packed.size() / 17; ++block) {
            packed[block * 17] = 122 + block % 11;
            for (int j = 0; j < 16; ++j) {
                packed[block * 17 + 1 + j] = (block * 13 + j * 29) % 256;
            }
        }
        std::vector<float> activations(k * columns);
        for (int i = 0; i < columns * k; ++i) {
            activations[i] = float((i * 109 + (i / 32) * 23) % 255 - 127);
        }
        ggml_backend_tensor_set(weights, packed.data(), 0, packed.size());
        ggml_backend_tensor_set(input, activations.data(), 0, ggml_nbytes(input));
        std::vector<uint8_t> copied(packed.size());
        ggml_backend_tensor_get(weights, copied.data(), 0, copied.size());
        if (copied != packed) return 2;
        if (ggml_backend_graph_compute(backend, graph) != GGML_STATUS_SUCCESS) return 2;
        std::vector<float> actual(columns * rows);
        ggml_backend_tensor_get(output, actual.data(), 0, ggml_nbytes(output));

        std::vector<float> decoded(k);
        for (int row = 0; row < rows; ++row) {
            traits->to_float(packed.data() + row * (k / 32) * 17, decoded.data(), k);
            for (int column = 0; column < columns; ++column) {
                double reference = 0;
                double tolerance = 0;
                for (int j = 0; j < k; j += 32) {
                    float peak = 0;
                    for (int i = j; i < j + 32; ++i) {
                        peak = std::max(peak, std::abs(activations[column * k + i]));
                    }
                    // Half a Q8 quantization step, plus its FP16 scale rounding.
                    for (int i = j; i < j + 32; ++i) {
                        reference += double(decoded[i]) * activations[column * k + i];
                        tolerance += std::abs(decoded[i]) * peak * (0.5 / 127 + 1.0 / 1024);
                    }
                }
                const auto value = actual[column * rows + row];
                const double error = std::abs(value - reference);
                failures += !std::isfinite(value) || error > tolerance + 0.00001 * std::abs(reference);
                max_error = std::max(max_error, error);
                std::printf("%d %d %d %a\n", columns, column, row, double(value));
            }
        }
        ggml_backend_buffer_free(buffer);
        ggml_free(ctx);
    }
    ggml_backend_free(backend);
    std::fprintf(stderr, "MXFP4 GPU graph: 768 outputs, %d failures, max absolute error %.9g\n",
                 failures, max_error);
    return failures ? 1 : 0;
}
