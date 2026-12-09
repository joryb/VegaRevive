#pragma once

// Pinned ggml's device-side GCN list omits Raven, while the host already
// selects GCN launch dimensions for gfx902. Both sides must agree on the
// number of waves that initialize the MMVQ reduction's shared memory.
#if defined(__gfx902__) && !defined(GCN)
#define GCN
#endif
