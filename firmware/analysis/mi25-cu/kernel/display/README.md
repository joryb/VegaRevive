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

## Verified Linux output and boot default

The green MI25 drove a visible desktop through MiniDP to HDMI on DP-4
at 1600 × 900, 60 Hz. Both GPUs reported 64 CUs. See the
[connector snapshot](green-connected.json) and [findings](../../FINDINGS.md).

On 2026-12-20 the workstation default changed to vr-dp-155. The
[entry example](grub-entry.example) uses a placeholder root UUID.
The [GRUB setting](99-vegarevive.cfg) depends on that entry existing.
The service expects display.ko and a checksum file named SHA256SUMS
in /usr/local/lib/vegarevive-dp-155. Use the contents of MODULES.sha256
for that installed checksum file. The release SHA256SUMS covers compressed
downloads. This build is pinned to Ubuntu 6.8.0-155-generic and the
verified board locations. The separate ACPI lax option is absent.

Keep the GT 730 available for preboot access. The stock recovery entry
vr-ecam-auto uses the distribution driver and needs a separate display
output. To restore the previous default on this host, set GRUB_DEFAULT
to vr-ecam-auto in /etc/default/grub.d/99-vegarevive.cfg and run update-grub.
Automatic cold boot, operation without the GT 730 and firmware-stage
video output have not been verified.
