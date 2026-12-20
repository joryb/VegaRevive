# MI25 workstation findings

## 2026-12-18 · Stock baseline

**Conversion on hold.** Neither board has been flashed. The brown board's
power delivery capacity is unknown. Keep the green board as a stock reference.
The [original comparison](README.md) documents CU masks, firmware versions,
HBM identification, and the limits of the ATOM simulation.

| Image | Active CUs on this host | Socket limit | Raw TDC field | VDDC regulator ID | VDDC object bytes |
|---|---:|---:|---:|---|---:|
| Brown MI25 (03:00.0) | 56 | 110 W | 300 | 0x1a | 190 |
| Green MI25 (06:00.0) | 64 | 260 W | 300 | 0x08 | 202 |
| AMD WX 9100 | Untested | 170 W | 300 | 0x1a | 202 |
| HP WX 9100 | Untested | 170 W | 300 | 0x08 | 202 |

The live active, default and maximum power caps agreed with the MI25
firmware limits. Relative to brown, green's configured limit is 150 W
higher (+136%) and either WX limit is 60 W higher (+55%). These are
configured ceilings. Actual draw and sustainable board capacity are separate
questions. Matching TDC fields establish neither.

Brown's extra CU routine can explain the observed mask under one simulated
starting condition. Fused or defective units remain possible. The eight
inactive CUs have no demonstrated operating stability.

## Voltage regulator evidence

The [decoded comparison](voltage.json) uses the
[Linux v6.8 ATOM object definitions](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/include/atomfirmware.h#L3469-L3487).
Four of five objects match byte for byte across all four images. Only
VDDC mode 3, the core regulator I²C initialization sequence, differs.
All use I²C ID 0x06 and raw slave address 0x60. Each sequence is distinct,
even within pairs sharing a regulator ID. Controller model and register
semantics remain unverified.

| Zero-based brown write index | Brown | Green | AMD WX | HP WX |
|---|---|---|---|---|
| 16 | 94=55 | 94=96 | 94=7b | 94=30 |
| 18 | 93=a0 | 93=a0 | 93=85 | 93=85 |
| 43 through end | 75=e3 | e8=04, 71=00, 72=00, 24=80 | 30=00, 31=00, 32=0f, 33=f0 | 30=00, 31=00, 32=0f, 33=f0 |

Values are hexadecimal register/data pairs in firmware order. Index 43
shows the differing suffix, preserving repeated register writes. No live
registers were accessed. Brown and green have identical GPIO pin lookup
tables. Brown's UMC and VRAM tables differ from all three candidates
despite the shared HBM part string. See [table hashes](summary.json).

From the repository root, use the four private images in the same order
as the original comparison. The decoder verifies each digest.

```sh
PYTHONPATH=. python3 firmware/analysis/mi25-cu/voltage.py \
  "$BROWN_ROM" "$GREEN_ROM" "$AMD_WX_ROM" "$HP_WX_ROM" > /tmp/mi25-voltage.json
diff -u firmware/analysis/mi25-cu/voltage.json /tmp/mi25-voltage.json
```

## Cooling and power observations

On the ASUS X99-A, BIOS 3801, Ubuntu kernel 6.8.0-155-generic, nct6775
identified an NCT6791D-compatible chip. ACPI reserved 0x290–0x299 for
\_GPE.HWM, overlapping 0x295–0x296. The temporary probe was unloaded.
Only unused GPU fan inputs appeared. External fan RPM remains unverified.

In separate short green-card Qwen 7B Vulkan runs before and after the
Wathai intake change, peak edge/junction/HBM readings were 42/62/52 °C
and 28/46/38 °C. Starting edge temperatures also differed (36 vs 22 °C).
The later Vulkan run completed at 59.92 tokens/s with a 260 W peak sample.
A separate ROCm run stopped at a 264 W sample. The trace ends there,
so excursion duration is unknown. These runs do not qualify sustained operation
or establish brown's power capacity.

## Open evidence checklist

- [ ] Obtain paired front and rear PCB photographs with matching orientation.
      Record PCB revisions and unpopulated footprints. Redact serial labels.
- [ ] Compare PWM controller markings, phase doublers, populated power stages,
      MOSFET part numbers, inductors, shunts and capacitor banks by rail.
      Confirm phase topology independently of inductor count.
- [ ] Verify component ratings, cooling contact and controller register meanings.
      Visible similarities alone cannot qualify a higher power limit.
- [x] Identify reported SPI type and capacity and verify repeated full-size reads.
- [ ] Verify hardware recovery
      with an independent programmer. The 47,616-byte brown and 64,512-byte green
      driver images cover the declared option ROM only. Keep raw images private.
- [x] Separate the CC and user inactive masks on both boards.
- [ ] Establish whether inactive CUs are functional and whether
      stock voltage initialization and power limits can be preserved.
- [ ] Verify external tachometer mapping before sustained qualification.

Append dated observations with board identity, method, result and remaining
uncertainty. Preserve the stock baseline when updating the checklist.

## 2026-12-18 · Offline CU target experiment

[Model results](model_target.json) show identical VDDC, VDDMEM and VDDCI
lookup values and GFX voltage indices. The clock schedules differ, so equal
lookup values cannot establish equal operating voltages at a given frequency.
No regulator, clock or power settings were changed.

Changing the target from 14 to 16 in a temporary copy of command 3d yielded
no added user mask writes in the five simulated cases. With identical initial
masks per engine and no other user masks, modeled totals range from 56 to 64.
This does not test silicon, firmware acceptance or board stability. No ROM
was generated. Reproduce from the research branch root with

```sh
PYTHONPATH=. python3 firmware/analysis/mi25-cu/model_target.py "$BROWN_ROM" "$GREEN_ROM"
```

## 2026-12-18 · PCI image and SPI access audit

Three fresh reads per board from amdgpu_vbios matched the respective archived
images and [SHA-256 values](summary.json) byte for byte. These are repeated
exports of driver data, not independent reads of the physical flash.

| Board | Export bytes | Header length in 512-byte blocks | PCIR blocks | Last-image flag | Sum mod 256 |
|---|---:|---:|---:|---|---:|
| Brown | 47616 | 93 | 93 | Set | 0 |
| Green | 64512 | 126 | 126 | Set | 0 |

Both exports include the entire declared PCI image. The checksum does not
establish signature acceptance, chip capacity or contents beyond this image.
The [Linux 6.8 AMDGPU ROM reader](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/amdgpu_bios.c#L156-L186)
uses header length on its direct ROM path.

Neither board exposed an assigned PCI expansion ROM range, MTD device or
SPI flash interface on this boot. The sysfs ROM file size is not evidence
of physical capacity. No AMDVBFlash utility was installed. No PCI decode,
binding or register changes were made. Physical chip identification and
verified full-device readback remain open. Keep the original exports unpadded.

## 2026-12-18 · AMDVBFlash 4.104 EXTERNAL

The [Linux archive](https://www.techpowerup.com/forums/attachments/amdvbflash4-104e-linux-zip.314661/)
matched the SHA-512 in the [AUR 4.104e recipe](https://aur.archlinux.org/cgit/aur.git/plain/PKGBUILD?h=amdvbflash).
This establishes agreement with the community package. AMD publisher
authentication remains unverified. Local ELF SHA-256
`b546512fa572894290057b30cea8af77b2c41dd3a3a9cabb71e4dd24b7b92314`.

Isolated offline file inspection succeeded for both archived images.
Both report device 6860, subsystem 1002:0C35. Dates are copied as displayed.

| Card | Product field | BIOS version | BIOS date |
|---|---|---|---|
| Brown | Vega10 D05133_110W 64Mx128 852e/945m | 016.001.001.000.247666 | 08/11/20 05:24 |
| Green | Vega10 D05133 64Mx128 852e/945m | 016.001.001.000.000000 | 09/21/17 13:00 |

The brown product string supports an explicit 110 W firmware profile.
It cannot establish PCB design, original factory programming or VRM capacity.

The help lists adapter information and a size-selectable BIOS save.
In an isolated inventory run, the program read both PCI configuration and
resource files, then requested /dev/mem with O_RDWR and O_SYNC for each.
The sandbox exposed no physical memory device. Inventory returned
"Adapter not found". SPI identification, capacity and full readback
remain unverified. No flash command ran.

## 2026-12-18 · Full-capacity readback confirmed

With authorized physical memory access, AMDVBFlash 4.104 EXTERNAL reported
M25P80 (1024 KiB) and a passing ROM test for each adapter. The earlier
restricted inventory result is superseded. Three separate saves per board,
alternating adapters, each returned 1,048,576 bytes. Each triplet was
byte-identical. Each image starts with the exact archived PCI VBIOS and
contains additional data beyond it. Keep full dumps private.

| PCI bus | Adapter | Tool checksum | SHA-256 of full image |
|---|---:|---|---|
| 03 (brown) | 0 | 0xFE39 | `fb255131838405d2e0d44eef0f6752180f86d376e5fb6a75901c07f973449adb` |
| 06 (green) | 1 | 0xA28C | `10f3bd093dfc82e1b29f5aec0764122e806df2d0758677cb6f42162c9e29785c` |

Both cards remained bound to amdgpu with original VBIOS versions and
110 W / 260 W caps. The utility identified the chip type electronically.
Physical markings, external recovery and acceptance of modified images
remain unverified. No write, erase, unlock or tuning commands were used.

## 2026-12-19 · Full-image comparison and workstation inventory

All six reads matched the archived hashes. Comparing the brown and green
images at identical offsets found 597,701 different bytes out of 1,048,576
(57.00%), including 542,867 at or beyond 128 KiB. Relocation and padding
contribute to this count. It does not measure functional differences.

| Observation | Brown | Green |
|---|---:|---:|
| PSP directory offset | 0x5640 | 0x9a04 |
| Directory checksum | Pass | Pass |
| Entries | 24 | 23 |
| Type 0x13 bytes | 163,840 | 98,304 |
| Type 0x23 | 16 KiB all zero | 20 KiB with data |
| Type 0x3e | 4 KiB | Absent |
| Trailing 0xff bytes | 65,536 | 131,072 |

Comparing bounded ROM-relative candidate ranges by type, six shared entries
match exactly (0x00, 0x03, 0x07, 0x09, 0x14 and 0x21). The other 17
shared entries differ. All bytes outside the union of these ranges are
0x00 or 0xff. Ranges can overlap. Directory checksums do not establish
signature acceptance, hardware compatibility or which fields are unique
to a physical board. Keep the brown image intact. Neither a green-image
transplant nor a change to the brown image has been validated.

[Comparison data](spi_compare.json) records the per-entry digests and
64 KiB block counts. Reproduce from the research branch root with the
private directory containing brown1.rom through brown3.rom and green1.rom
through green3.rom.

```sh
PYTHONPATH=. python3 firmware/analysis/mi25-cu/spi_compare.py "$SPI_DIR" | cmp - firmware/analysis/mi25-cu/spi_compare.json
```

SMBIOS reported five 4 GB Corsair modules in A1, B1, B2, C1 and D1 and
one 16 GB module in D2, all configured at 2133 MT/s. Linux reported
36,849,064 KiB total usable memory. No memory stability test was run.
The operator confirmed fan installation. Linux exposed only the two unused
GPU fan inputs. External RPM and airflow remain unmeasured. Edge readings
were 24 °C (brown) and 21 °C (green) at inspection, without a load test.

## Separate CU mask fields on stock cards

2026-12-19

Three observations agreed on both idle boards under Ubuntu 6.8.0-155-generic.
Each row below applies to all four engines, shader array 0. The
[register readings](masks.json) reproduce the active masks and counts from
the independent DRM queries on [brown](03.txt) and [green](06.txt).

| Card | CC inactive | User inactive | Active | CUs per engine | Total |
|---|---|---|---|---:|---:|
| Brown | 0x0000 | 0xc000 | 0x3fff | 14 | 56 |
| Green | 0x0000 | 0x0000 | 0xffff | 16 | 64 |

The brown user mask accounts for all eight inactive CUs. Its pattern matches
the [simulation](model_target.json) with zero initial inactive bits. The
amdgpu disable_cu parameter was unset. These observations favor a firmware
mask explanation. They do not trace the boot-time writer, directly measure
fuses, or demonstrate that the inactive units can run correctly. The cards
also have different PCI revision IDs (brown 06, green 00).

The [read-only collector](read_masks.py) checks the local kernel, PCI IDs,
driver, VBIOS and idle status. It opens amdgpu_regs read-only using the
[banked debugfs interface](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/amdgpu_debugfs.c#L45-L184).
The kernel temporarily selects each shader engine and restores broadcast
selection. No CU mask writes are issued. The high 16 bits of each adjacent
register are combined according to the
[gfx9 driver](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/gfx_v9_0.c#L7188-L7202).

## 2026-12-19 · Bounded RAM test

Ubuntu memtester 4.6.0 with MEMTESTER_TEST_MASK=0x43 completed one pass
on six concurrent 4 GiB locked allocations (24 GiB total). Each worker
reported success for Stuck Address, Random Value, Compare XOR and Compare
AND and returned zero. The earlier single 24 GiB run timed out after passing
the first two checks. This is a sampled system test. Physical DIMM coverage
is unknown and the remaining RAM and other test patterns are unqualified.

## 2026-12-19 · Can stock AMDGPU isolate the brown card?

No setting of the stock disable_cu module parameter exposes an additional
brown CU while preserving all green CUs on these two devices. The parameter
was unset and read-only. No boot or hardware changes were made.

The [parser](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/amdgpu_gfx.c#L105-L146)
selects engine, shader array and CU globally without a PCI device selector.
The [gfx9 initialization path](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/gfx_v9_0.c#L7174-L7236)
skips a zero request and replaces the user field for a nonzero request.
The Ubuntu 6.8.0-155-generic module on disk and loaded module shared build ID
74347deed7da3cad5ffe18bf7e0f95be4039a4bc. Inspection of the compiled
gfx_v9_0_get_cu_info confirmed the conditional skip before the active-mask read.

[Offline enumeration](driver_masks.json) covered all 65,536 requests per
engine. Engines are independent in this model. A nonzero request leaves at
most 15 active CUs per engine on either board. Zero preserves the existing
14 brown and 16 green. The resulting arithmetic ceiling of 60 brown CUs
would cost at least four green CUs. It is not a validated operating point.
Reproduce with `python3 -I firmware/analysis/mi25-cu/driver_masks.py`.

KFD reported 224 and 256 SIMDs at four per CU. The
[DRM query](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/amdgpu_kms.c#L915-L921)
uses cached CU topology. A live register edit could leave that topology stale.
Both PCI functions advertised only bus reset. No mask change or reset was
attempted, so restoration is untested. A future isolated experiment would
need device-specific initialization, consistent topology and verified rollback.

## 2026-12-19 · Diagnostic build

Built stock and [diagnostic AMDGPU modules](kernel/README.md) off-tree.
The incremental build took 8.7 seconds after the initial 22-job build.
The offline selector accepted the brown snapshot and rejected green and
13 changed inputs. Both builds matched the installed vermagic. The local
modprobe could not parse this Ubuntu kernel's variable-length symbol
records. Direct ELF section comparison confirmed stock __versions matched
the distro module byte for byte. The diagnostic added only sha256 with
CRC 0xe39b2ea5 matching Module.symvers. No module was installed or loaded.
These checks do not establish runtime behavior or test inactive CUs.

## 2026-12-19 · One-boot live selector test passed

Ubuntu 6.8.0-155-generic loaded diagnostic build
`73112418282e892e94e8f9092e501e4e9c8cd6a9`. The oneshot service exited
successfully. Only 0000:03:00.0 logged the VegaRevive match. DRM reported
56 and 64 active CUs on brown and green respectively. KFD agreed at
224 and 256 SIMDs. Both retained their stock VBIOS versions and 110 W
and 260 W limits. No ACK errors or GPU resets appeared in the boot log.
The kernel flagged the unsigned external module (OE). GRUB cleared the
one-time entry and retained vr-ecam-auto as default. This verifies live
selection only. No inactive CUs were enabled or tested.

## 2026-12-19 · Manual brown-only 60 CU trial staged

GRUB entry vr-cu60-155 uses the trial module with build ID
5f5db1813dffb5b2b83ba0f066295590f0252d11. The normal vr-ecam-auto default
was retained and no next entry was queued. Offline selector and mocked
register tests passed, including failed writes and failed restoration.
Module symbol versions match the earlier diagnostic. The trial targets
one additional CU per engine and leaves the existing power configuration
alone. Hardware behavior, stability and numerical results remain untested.

## 2026-12-19 · Live 60 CU enumeration passed

The manual trial boot loaded the expected module build and logged the brown
match only. [Live masks](masks60.json) compared with [stock](masks.json)
show bit 14 newly active on every brown engine. Green remained identical.

| PCI address | User inactive per engine | DRM CUs | KFD SIMDs | rocminfo CUs | Cap | Idle edge / junction / HBM °C |
|---|---|---:|---:|---:|---:|---|
| 03:00.0 | 0x8000 | 60 | 240 | 60 | 110 W | 25 / 29 / 26 |
| 06:00.0 | 0x0000 | 64 | 256 | 64 | 260 W | 23 / 24 / 26 |

Both CC inactive fields stayed zero. Both firmware versions matched stock.
The kernel logged the unsigned module warning. No ACK error, GPU reset
or ring timeout was observed during inspection. GRUB retained vr-ecam-auto
with no next entry queued. Enumeration alone cannot establish arithmetic
correctness, individual CU execution, stability under load or performance.

## 2026-12-19 · Brown 60-CU short arithmetic checks

A single HIP dispatch of 4,096 wave64 blocks ran on 0000:03:00.0.
The [probe](coverage.cpp) recorded HW_REG_HW_ID for each lane, decoded
gfx900 shader engine bits 14:13 and CU bits 11:8, and compared 16 rounds
of unsigned arithmetic and FP32 multiply-adds against an integer CPU
reference. The FP32 inputs and intermediate sums are exactly representable.

[All 262,144 records matched](coverage60.txt). Every engine reported
CU IDs 0 through 14. Each newly visible ID 14 executed 68 waves, totaling
17,408 checked lanes across the four engines. No ID 15 was observed.
A [separate smoke test](blas60.json) checked 1,048,576 vector elements
and passed rocBLAS and hipBLAS SGEMM. Only the first probe tracked CU IDs.

Both tests used a 12-second process deadline and sampled both boards with
25 ms sleeps, stopping on invalid telemetry, temperatures at or above 70 °C
or a sample exceeding the stock power limit. Highest observed brown
edge/junction/memory readings were 26/32/27 °C. Short dispatches can
fall between samples. External fan RPM was unavailable. These checks
do not establish sustained stability, performance or CU 15 functionality.
Raw sensor traces are stored locally in the stock evidence check60 folder.

## 2026-12-19 · Brown 64-CU boot candidate

The separate vr-cu64-155 GRUB entry uses module build ID
4d2dd24688316e2158b6f99e2da5224b41203ab6. The opt-in trial checks the
stock boot masks and brown firmware digest before explicitly clearing
the user field on each engine. The standard setter skips zero requests.
The trial requires a full active mask on every engine. Offline selection,
mocked register writes, failure and restoration tests passed. The stock
and 60-CU entries are retained. No firmware, clock or power table was
changed. Runtime enumeration and CU 15 arithmetic remain unverified.

## 2026-12-19 · 64-CU boot and brown arithmetic results

The expected trial build loaded and logged a match only on brown.
[Live registers](masks64.json) agreed before and after the checks. Each
engine on both boards had active mask 0xffff and zero CC and user inactive
fields. DRM and rocminfo reported 64 CUs per board. KFD reported 256 SIMDs
each. Firmware IDs and power caps stayed stock (110 W brown, 260 W green).

Built [the HIP probe](coverage.cpp) for gfx900 with -DEXPECTED_CUS=64.
[Every brown CU](coverage64.txt) returned 4,096 checked lanes. All 262,144
integer and FP32 result pairs matched the CPU reference. CU15 across four
engines accounted for 16,384 lanes. CU14 and CU15 together accounted for
32,768. The [separate vector and matrix check](blas64.json) passed
1,048,576 vector elements and both rocBLAS and hipBLAS SGEMM.

The short runs used the same 12-second deadline and sensor checks as the
60-CU trial. Highest sampled edge, junction and HBM values were 27, 32
and 27 degrees Celsius. External RPM was unavailable. The unsigned module
warning was present. No ACK error, ring timeout, reset or GPU fault was
seen during inspection. No long-duration or performance claim follows
from these checks. The one-time GRUB entry cleared, leaving vr-ecam-auto
as the default. The 64-CU configuration is driver-dependent.

## 2026-12-19 · Short inference comparisons on 64 CU brown

[Measurements](evidence/inference64.csv) matched stock output text in all
12 runs. The stories260K model used six GPU layers and 64 generated tokens.
Five fresh runs per backend yielded medians of 1175.33 tokens/s on ROCm
and 1288.66 on RADV Vulkan, within 0.5% of single stock readings. No
demonstrated gain. Vulkan was limited to RADV after the GT 730 took
index zero. PCI addresses and offload counts were checked in server logs.
Qwen2.5-0.5B used 12 tokens and microbatch 8. ROCm with four GPU layers
on brown measured 40.90 tokens/s. The 4:21 two-card split measured
132.02 tokens/s with all 25 layers on GPU. The earlier stock split
measured 130.07. These are short checks, not sustained benchmarks.

## 2026-12-19 · Green MiniDP experiment staged

Green matched all ten compared HP WX 9100 command tables and all six
declared HPD and DDC dependencies. Brown matched seven of ten HP commands.
Both expose zero connectors under their own display tables. The GT 730
provided the connected DVI-D output. The [manual test](kernel/display/README.md)
passed offline checks and retains the brown 64 CU option. It is unbooted.
Actual monitor output, adapter compatibility and headless platform POST
remain unresolved. The stock boot default and SPI firmware are unchanged.

## 2026-12-19 · X99-A sensor trial

The manual fan test profile loaded nct6775 with lax ACPI resource
enforcement. NCT6791 appeared at ISA 0x290. Six samples spaced 1.6 s
apart showed fan1 2749–2836 RPM, fan2 907–941 RPM and fan4 2836–3020
RPM. Channels 3, 5 and 6 reported zero. No physical header mapping was
verified. SYSTIN read 24 °C and CPUTIN 35.5 °C. AUXTIN1 held at 102 °C
with no confirmed physical source. The kernel still warned about concurrent
ACPI access at 0x295–0x296 and possible instability. No PWM writes or
load tests were performed. Both GPUs still enumerated 64 CUs with stock
power caps. The one-time entry cleared and vr-ecam-auto remained default.

## 2026-12-20 · Green MiniDP visible output confirmed

The operator confirmed a working picture through the MiniDP-to-HDMI
adapter. On this boot the [green connector snapshot](kernel/display/green-connected.json)
showed DP-4 connected and enabled with one valid 128-byte EDID block.
Kernel DRM state mapped DP-4 to active crtc-0 at 1600 × 900, 60 Hz.
The other five candidate connectors and all GT 730 outputs were disconnected.
No link training failures were observed in the kernel log. The GT 730
was still installed. This establishes Linux display output on this setup.
Display at POST, GRUB and cold boot without the GT 730 remain untested.
The stock default does not request the green display module.

## 2026-12-20 · Working MiniDP entry selected as default

The generated GRUB configuration changed only the default from vr-ecam-auto
to vr-dp-155. Both configuration files passed syntax checks and there was
no one-time override. The active module build ID and kernel arguments were
verified against the selected entry. The [boot archive](kernel/display/README.md)
retains the recovery procedure. No reboot was performed for this change.

## 2026-12-20 · Default reboot with GT 730 installed

After a normal reboot the operator reported a blank MI25 display until
Ubuntu loaded the driver. GRUB retained vr-dp-155 with no override.
Linux identified 07:00.0 (GT 730) as boot VGA. Green 06:00.0 had
boot_vga=0 and registered fb0 with AMDGPU. DP-4 was connected at
1600 × 900, 60 Hz. Both DRM queries returned 64 CUs. This confirms desktop
output after driver initialization. Booting without the GT 730 and preboot
output on the GT 730 were not tested in this run.

### Early MiniDP boot trial (Linux display confirmed)

On 6.8.0-155-generic the GT 730 owns boot VGA. The working green display profile starts the driver around 15.14 s and registers fb0 around 15.42 s. Separate vr-early-155 duplicates vr-dp-155 with vegarevive_early=1 and a private initramfs. The early-display/vr-hook and vr-early scripts go in hooks/ and scripts/init-premount/ respectively in a private initramfs-tools config. Verified extracted module and 16 firmware files against host, dependency resolution and loader help in merged chroot. The systemd service skips when amdgpu is loaded. Check kernel log for VegaRevive early, GPU initialization and fb0 after testing. No ROM writes.

Separate early-display/build-usb.sh uses GNU EFI, dosfstools and mtools in an empty build directory containing inventory.c. QEMU q35/OVMF boot showed the simulated PCI display and GOP handles. Inventory only, no display initialization. No physical USB tested.

Hardware trial with vegarevive_early=1 confirmed. GT 730 remained boot VGA. Early hook started at 8.975 s, green fb0 registered at 13.275 s (about 2.15 s earlier), brown enumerated 64 CUs at 14.663 s and module load completed at 14.881 s. User saw no GRUB on green. One-shot selection cleared.

## 2026-12-20 · Physical UEFI inventory and fan-controlled desktop

The USB inventory ran on the ASUS X99-A. The operator photo shows
03:00.0 (1002:6860), 07:00.0 (10de:1287) and one GOP path under
PciRoot(0)/Pci(0x1,0x0)/Pci(0x0,0x0), matching the GT 730. Green
06:00.0 was absent from the printed list. This limited PCI I/O handle
scan cannot establish why. Linux enumerated both MI25s. Green DP-4
became connected and enabled after moving HDMI from the GT 730 and
the operator confirmed a working picture. No MI25 GOP was demonstrated.

CHA_FAN3 was identified as NCT6791 PWM4 by a timed pulse and audible
confirmation. The GPU-based curve is enabled on vr-dp-fans-155. The
previous display profile remains available as vr-dp-155. See the
[checkpoint](kernel/wathai/README.md) for measurements, ACPI limitations,
installed files, the two retained menu entries and recovery instructions.

## 2026-12-20 · Dual thermal run

[30-minute FP32 measurements and load limits](thermal-20261220/README.md)
record a moderate-load numerical pass on both boards and a separate heavy-load
abort at a 111 W sample on brown. Sustained full-power use remains unqualified.

## 2026-12-20 · Brown frequency and power sweep

[Measured clocks, VDDGFX and throughput](thermal-20261220/brown-curve/README.md)
include the operator-reported EVGA SuperNOVA G2 1300 W PSU, a 109 W guard
stop and a successful one-minute K=3072 repeat. The 110 W cap is unchanged.

## 2026-12-20 · Matched FP32 workloads

[Sixteen single-card tests](thermal-20261220/paired/README.md) found near-equal
throughput at K=3072 and a 12°C higher peak brown junction temperature.
The power caps and automatic DPM remained unchanged.

## 2026-12-20 · 8K Vulkan inference

[GPT-OSS-20B and Qwen4-35B-A3B results](inference-8k-20261220/README.md)
include the dual 1:2 Qwen pass, the 2:3 power stop, matched single-card
GPT runs and two independent concurrent instances. No hardware changes.

## 2026-12-20 · Qwen4 prefill and sensor display

[Guarded batch trials and fixed-length results](inference-8k-20261220/prefill/README.md)
cover the partial 64K lookup, power stops and 13/27 split.
The [X99-A lm-sensors display rules](kernel/wathai/vegarevive-x99a.conf)
mirror /etc/sensors.d on this machine. They hide unmapped zero-limit
inputs, absent intrusion switches and passive card fan channels. Use
`sensors -c /dev/null` for the raw view. Fan control reads sysfs directly.
