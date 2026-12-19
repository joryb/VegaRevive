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

## Experimental 64-CU build and boot archive

Start from the same pristine source used for the diagnostic. Apply only
`trial64.patch`, with `vr155.h` and `vr64.h` beside gfx_v9_0.c. Build as
above and save the output as trial64.ko. The 64-CU version explicitly
clears the user mask because the stock helper skips a zero request.
Run `gcc-13 -Wall -Wextra -Werror test64.c -o test64 && ./test64`
to exercise mocked selection, readback failures and restoration.

The [private prerelease](https://github.com/joryb/VegaRevive/releases/tag/mi25-cu64-6.8.0-155-20261219)
holds four compressed, unsigned modules. Verify downloaded files against
[SHA256SUMS](SHA256SUMS), decompress with `zstd -d *.ko.zst`, then check
[MODULES.sha256](MODULES.sha256) using `sha256sum -c MODULES.sha256`.
Keep the original signed Ubuntu driver installed. The included stock.ko is
a locally compiled reference build. The binaries retain compiler source paths.

| Archive directory | Module | Expected brown / green CUs |
|---|---|---|
| [boot-test](boot/boot-test) | diagnostic.ko | 56 / 64 |
| [boot60](boot/boot60) | trial60.ko | 60 / 64 |
| [boot64](boot/boot64) | trial64.ko | 64 / 64 |

The [GRUB example](boot/grub.cfg.example) replaces the root UUID with a
placeholder. PCI mapping, boot parameters, module checksums and firmware
identity are host-specific. Do not install the example verbatim. These
services were requested only by the corresponding kernel command lines.
The verification scripts are archived from the workstation. They expect
a local prior-boot-id file and a compiled [cu helper](../cu.c) in
`../../cu-review/cu` relative to the script directory.

For recovery on this workstation, boot **VegaRevive dual MI25 ECAM
automatic AMDGPU** (vr-ecam-auto). Leave the distribution module and
ordinary boot entry intact. Check for 56 brown and 64 green CUs after
stock boot. The experimental modules can taint the kernel, hang the host
or produce incorrect results. Short checks do not qualify sustained use.
