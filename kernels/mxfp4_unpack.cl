#include "mxfp4_unpack.h"
__kernel void mxfp4_table(__global unsigned *out, __global const unsigned *in) {
    unsigned i = __builtin_amdgcn_workitem_id_x();
    unsigned q = in[i];
    out[2*i] = vega_mxfp4_table(q);
    out[2*i+1] = vega_mxfp4_table(q >> 4);
}
__kernel void mxfp4_signed_magnitude(__global unsigned *out, __global const unsigned *in) {
    unsigned i = __builtin_amdgcn_workitem_id_x();
    unsigned q = in[i];
    out[2*i] = vega_mxfp4_signed_magnitude(q);
    out[2*i+1] = vega_mxfp4_signed_magnitude(q >> 4);
}
