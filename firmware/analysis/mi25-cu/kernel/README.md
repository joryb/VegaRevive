# Ubuntu 6.8.0-155 brown MI25 diagnostic

This patch adds one diagnostic message after gfx9 CU discovery. It does
not alter masks, clocks, power settings or firmware. The shared selector
checks PCI location, identity, revision, VBIOS digest and topology. The
kernel wrapper also requires an exact BIOS buffer length, the stock engine
layout and an unset disable_cu pointer. A longer driver buffer can prevent
a match. The live selector passed the one-boot test recorded in the findings log.

Run `python3 check.py` on the workstation for the offline predicate test.
It uses live PCI IDs and VBIOS names, archived hashes and saved masks.
It tests the predicate separately from the kernel wrapper.

## Isolated build

Use an empty work directory, Linux headers for 6.8.0-155-generic,
GCC 13, make, bzip2, patch and Ubuntu linux-source-6.8.0=6.8.0-155.155.
Set LAB to this directory's absolute path and TAR to the package's
linux-source-6.8.0.tar.bz2. The extra include path resolves the trace
headers in the external tree. No installation or module loading is needed.

```bash
set -eu
tar -xjf "$TAR" linux-source-6.8.0/drivers/gpu/drm/amd
src="$PWD/linux-source-6.8.0/drivers/gpu/drm/amd"
m="$src/amdgpu"
mkdir -p linux-source-6.8.0/include/trace
echo "609d44f12c488f25acd96a3fc5a54783c79d040ea08119e0be8e92542fa05e53  $m/gfx_v9_0.c" | sha256sum -c -
build_amd_diagnostic() {
    nice -n 10 make -C /lib/modules/6.8.0-155-generic/build M="$m" \
        FULL_AMD_PATH="$src" CC=gcc-13 -j22 \
        KCFLAGS="-g0 -I$PWD/linux-source-6.8.0/include/trace" modules
}
build_amd_diagnostic
cp "$m/amdgpu.ko" stock.ko
cp "$LAB/vr155.h" "$m/"
patch -d "$m" -p1 <"$LAB/diagnostic.patch"
build_amd_diagnostic
cp "$m/amdgpu.ko" diagnostic.ko
```

Keep this work directory for incremental builds. Rerun the build function
after edits to the extracted files. The module is unsigned. GCC 13.3.0
had a newer Ubuntu package revision than the kernel compiler. BTF generation
was skipped because vmlinux was unavailable.

## Experimental 60-CU build

For the trial build, start from the same pristine stock file and use
trial60.patch in place of diagnostic.patch. Copy both vr155.h and vr60.h
into the amdgpu directory. The parameter defaults off. The diagnostic
and trial patches are alternatives. No ROM file is modified.

Run the offline register test with
`gcc-13 -Wall -Wextra -Werror test60.c -o test60 && ./test60`.
It simulates register state and injected failures. It cannot check the
actual silicon. A failed immediate readback attempts to restore all four
masks and returns an initialization error. A later hang or numerical error
has no automatic rollback. Boot the stock driver to recover and verify
stock masks before further use. No workload is included.
