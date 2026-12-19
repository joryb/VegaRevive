# Green MI25 Linux display experiment

The active stock VBIOS exposes zero display paths. This experiment passes
a private, device-managed copy of its parser input to Display Core alone.
It appends the HP reference DisplayObjectInfo at 0xfc00 and adjusts the
length byte and table pointer in memory. The original image remains in use
for ATOM execution. No flashable image is produced. This cannot supply
preboot output. Six logical paths do not identify the wired physical port.

Use the same build tree as the [64 CU trial](../README.md). The tested
Ubuntu amdgpu_dm.c SHA-256 is
1911ca5dfeda0914404e31b94568277cf0942ac6caa16b87268ef3adf9db84c1.
Run generate.py with the green driver image and HP padded reference as
arguments and redirect stdout into a private vr_green_data.h. Place it
and vr_green.h in display/amdgpu_dm. Apply display.patch there with
patch -p1. The test.c harness needs both headers on the include path
and links with -l:libcrypto.so.3. Pass the green driver image to the test.
Keep generated data and this module private. The module embeds donor data.

Use only the manual vr-dp-155 entry on the test host with the GT 730
connected. Run check_display.py before and after connecting the adapter.
Confirm monitor detection, valid EDID, available modes and a visible desktop.
A black display can result from adapter incompatibility or an incorrect
route. Keep the fallback until testing a cold boot and recovery access.
