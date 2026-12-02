// Compile-only probe. Each workgroup is independent. A single group writes
// 64 predictable FP32 values. A runtime harness must choose one 64-item group.
__attribute__((reqd_work_group_size(64, 1, 1)))
__kernel void gfx900_probe(__global float *output) {
    const unsigned int i = __builtin_amdgcn_workitem_id_x();
    output[i] = (float)i * 2.0f + 1.0f;
}
