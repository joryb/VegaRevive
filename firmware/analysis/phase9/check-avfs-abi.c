// Compile/run on CPU against the pinned Linux SMU9 headers. No GPU access.
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include "smu9_driver_if.h"
_Static_assert(SMU9_DRIVER_IF_VERSION == 0xE, "driver interface mismatch");
_Static_assert(sizeof(AvfsTable_t) == 160, "AVFS table size");
_Static_assert(sizeof(AvfsDebugTable_t) == 388, "AVFS debug table size");
_Static_assert(sizeof(AvfsFuseOverride_t) == 128, "fuse override table size");
_Static_assert(offsetof(AvfsTable_t, DcBtcGb) == 128, "DC coefficient offset");
_Static_assert(offsetof(AvfsDebugTable_t, avgPsmVoltage) == 120, "debug voltage offset");
_Static_assert(offsetof(AvfsFuseOverride_t, InversionVoltage) == 76, "inversion voltage offset");
_Static_assert(offsetof(AvfsFuseOverride_t, P2VCharzFreq) == 92, "characterization clock offset");
_Static_assert(offsetof(AvfsFuseOverride_t, EnabledAvfsModules) == 96, "module mask offset");
int main(void) { return 0; }
