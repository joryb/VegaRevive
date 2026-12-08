# 07 — Hardware Qualification Audit & Required Improvements

*(Per audit instructions, this evaluates and fixes concrete gaps in VegaRevive's existing `validation/stock.py`, `validation/hardware.py`, `validation/platform.py`, `hip/*.cpp`, and `docs/FIRST_BOOT_RUNBOOK.md` rather than writing a generic runbook.)*

---

## 1. What VegaRevive's Existing Qualification Pipeline Gets Right

1. **Strict Per-Board Identity & State Invalidation (`validation/stock.py:69-158`):**
   Each physical card (`MI25-A`, `MI25-B`, `MI25-C`) has an isolated `0700` state directory binding serial number, manufacturing ID, PCB color, PCI BDF, device fingerprint, kernel release, and `boot_id`. Rerunning an earlier stage automatically invalidates downstream stages (`stock.py:137-142`).
2. **External CH341A 3-Read SPI Backup Gate (`firmware/recovery/CH341A.md`, `stock.py:176-204`):**
   Correctly requires **three distinct full-chip SPI reads (`1,048,576` bytes)** with matching SHA-256 hashes *before* live testing, avoiding the classic Linux trap of reading `/sys/bus/pci/devices/.../rom` (which only dumps the ~64 KiB shadowed legacy PCI Expansion ROM and **omits all 12 signed `$PS1`/SMU9/PSP payloads in `[0x20000, 0x100000)`**!).
3. **Process-Group Thermal & Tachometer Supervision (`control/thermal.py`, `validation/hardware.py:136-165`):**
   Polls sysfs temperatures (`temp1_input` edge, `temp2_input` junction/hotspot, `temp3_input` HBM2), package power, kernel fault logs, and an **external hwmon fan tachometer** every 250 ms, killing the workload's entire process group (`SIGKILL`) if airflow drops or temperatures exceed limits. (Critical because MI25 is a passive server card with `fan_parameters = 0x80` no-fan bit!)

---

## 2. Critical Technical Gaps & Bugs in the Current Qualification Implementation

### Gap 1: Missing 16 GiB Large-BAR (`BAR0`) Verification (`validation/hardware.py:89-95`)
- **Current Code (`pass_h01`):**
  ```python
  any(r["bytes"] and r["start"] and r["flags"] & 0x200 for r in report["resources"][:6])
  ```
- **Why It Fails on ASUS X99-A + 3 × MI25:**
  Each MI25 requests a **16 GiB prefetchable 64-bit `BAR0`** (`0x400000000` bytes) + `2 MiB` `BAR2` + MMIO `BAR5`. Three MI25s require **48 GiB of contiguous 64-bit PCIe MMIO aperture** above 4G.
  - If ASUS X99-A BIOS has **Above 4G Decoding = Disabled** or **CSM = Enabled (Legacy OPROM)**, either the motherboard hangs at POST code `94`/`96` (PCI Bus Assign Resources), OR the card falls back to a **256 MiB (`0x10000000`) visible aperture**!
  - Under `pass_h01`, a `256 MiB` BAR0 **passes `VR-H01`**, only for ROCm KFD / large allocation / peer mapping to fail mysteriously later!
- **Required Fix:** Verify `resources[0]["bytes"] >= 16 * 1024**3` (`17,179,869,184` B) and record `mem_info_vis_vram_total == mem_info_vram_total` from amdgpu sysfs. Note also: because stock MI25 has **no EFI GOP**, booting X99 with **CSM Disabled** requires a cheap UEFI-GOP helper display GPU (or serial/SSH headless boot on ASUS X99-A).

### Gap 2: `hip/vram.cpp` Only Tests `64 MiB` (0.39% of 16 GiB HBM2) and Hard-Caps at `256 MiB`
- **Current Code (`hip/vram.cpp:22-25`):**
  Defaults `bytes = 64*1024*1024` and rejects `--bytes > 268435456` (`256 MiB`).
- **Why This Is Dangerous on Ex-Datacenter MI25s:**
  Used enterprise MI25s frequently suffer from degraded HBM2 channels or thermal-marginal upper memory pages (especially above `75°C` HBM temp). Allocating 64 MiB tests **0.39% of VRAM** and misses page/bank faults in the upper 15.9 GiB!
- **Required Fix:**
  1. Raise `--bytes` ceiling in `hip/vram.cpp` to query `hipMemGetInfo(&free, &total)` and test **92–95% of free VRAM (`~14.8–15.2 GiB`)**.
  2. Add a **moving-inversion + pseudo-random + HBM2 bank-conflict stride** pass on GPU (verifying inside a GPU reduction kernel rather than copying `15 GiB × 6 patterns = 90 GiB` over PCIe in 1 MiB host chunks, reducing test time from minutes to `<2 seconds`!).
  3. Check `/sys/class/drm/cardX/device/ras/umc_err_count` (or `dmesg` `UMC` / `ECC` counters) before and after both VRAM and `thermal_30m` runs!

### Gap 3: Dual-PSU (`EVGA 1300W + 750W`) Electrical & Grounding Hazard on X99
- `docs/PHASE11_DEPLOYMENT.md:102-105` mentions an `EVGA 1300W` + `750W` PSU pair.
- **Hard Electrical Rule for Commissioning:**
  - **NEVER split one MI25's PCIe slot power (up to 66W on 12V) and its rear 8-pin EPS/PCIe auxiliary connectors across two different PSUs!** Voltage differential or delayed `PS_ON#` turn-on/fault-latched shutdown between PSU-A (motherboard 24-pin + PCIe slot 12V) and PSU-B (GPU 8-pin 12V) causes backfeeding across the card's 12V plane or brownout resets.
  - Note **connector pinout warning**: Radeon Instinct MI25 uses **PCIe 8-pin (`6+2` / dual 8-pin PCIe, NOT CPU EPS12V 8-pin—Wait: VERIFY PHYSICAL BOARD SILKSCREEN/KEYING!)**—some server accelerators (like Tesla K80/P100/M40) use **CPU 8-pin EPS12V** (reversed 12V/GND polarity vs PCIe 8-pin!), whereas AMD Radeon Instinct **MI25 uses standard PCIe 8-pin + 6-pin (or dual PCIe 8-pin depending on OEM SKU)**! **`FIRST_BOOT_RUNBOOK.md` says `--connectors-verified` without explicitly warning the operator to continuity-check 12V (yellow) vs GND (black) pins against the PCB header with a multimeter before powering on!** Add a mandatory multimeter pinout check step to `FIRST_BOOT_RUNBOOK.md`—plugging an EPS12V cable into a PCIe 8-pin GPU header (or vice versa) causes an instant dead short!
  - Furthermore, a single healthy **EVGA 1300W** PSU easily powers `Xeon E5-2690v4 (135W)` + `ASUS X99-A (~60W)` + `3 × MI25 @ 200W SVI2 (~245W wall/card × 3 = 735W)` = **`~930W` total DC load (`71%` of 1300W)** on a single common ground plane—**eliminating dual-PSU hazards completely** unless running >250W SVI2 per card!

### Gap 4: Hardcoded PCIe Width `[8, 16, 16]` & Missing PCIe AER Error Check
- **ASUS X99-A Slot Reality (40-lane CPU):**
  - `PCIEX16_1`: x16, `PCIEX16_2` / `PCIEX16_3` / `PCIEX16_4` layout depends on ASUS X99-A 3-way switch and whether an M.2 x4 SSD is installed (on ASUS X99-A, **M.2 shares bandwidth with `PCIEX16_4` / `PCIEX16_3`**, dropping the 3rd GPU to `x8` or `x4`!).
  - `validation/platform.py:50` rejects anything except `[8, 16, 16]`. Change this to accept `min(widths) >= 4` with a structured warning if `<8`.
  - Add **PCIe Advanced Error Reporting (`AER`)** baseline/post-load delta checks (`/sys/bus/pci/devices/<BDF>/aer_dev_correctable` and `aer_dev_nonfatal`): riser cables or dusty server fingers on X99 often negotiate Gen3 x16 at idle (`2.5 GT/s` PCIe power-save!) and throw `BadTLP`/`RxErr` storms under `8.0 GT/s` DMA load! Also note: `amdgpu` drops idle PCIe speed to `2.5 GT/s` (`Gen1`) via DPM (`pp_dpm_pcie`), so `validation/topology.py:26` reading `current_link_speed` at idle will see `2.5 GT/s` instead of `8.0 GT/s` unless checked under load or compared against `max_link_speed`!

### Gap 5: Junction (`Hotspot`) & `HBM` Temperature Ceilings in `control/trial.py:78`
- `control/trial.py:78` hard-caps **every** `temp*_input` sensor policy at `<= 90000` m°C (`90°C`).
- Vega 10 (`amdgpu`) exposes:
  - `temp1_input` (`edge`, VBIOS limit `85°C`—keep `<= 78°C`),
  - `temp2_input` (`junction`/`hotspot`, VBIOS limit `105°C`—reads `15–22°C` hotter than `edge` under full FP16 GEMM load, routinely hitting `88–92°C` even with strong blower airflow!),
  - `temp3_input` (`mem`/`HBM2`, VBIOS limit `95°C`—**most critical sensor on Vega 10**: HBM2 refresh/retention errors rise sharply above `85°C`; enforce `temp3_input <= 80000` m°C!).
- Differentiate per-sensor ceilings (`edge <= 80°C`, `mem/HBM <= 80°C`, `junction <= 95°C`) so normal Vega 10 hotspot deltas don't falsely abort valid runs while HBM2 stays strictly cool (`<= 80°C`).
