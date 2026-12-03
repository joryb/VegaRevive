# MI25 SMC DPM 3.1 reconstruction

The MI25 community ROM (`9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26`)
contains ATOM master data table index 2 at `0x9b74`, revision 3.1, with
`0x3c0` bytes. The corresponding master pointer is absent in the WX9100
reference. The two little-endian words at table offsets `+4` and `+6` point
to two candidate substructures whose sizes and member offsets agree with the
SMU9 host ABI compiled from the pinned kernel header. The wrapper bytes
between `+8` and `+0x24` remain unidentified. [ATOM data master layout](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/include/atomfirmware.h), [SMU9 driver ABI](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/inc/smu9_driver_if.h)

| Substructure | Relative offset | ROM offset | Length |
|---|---:|---:|---:|
| SMU9 `PPTable_t` candidate | `0x024` | `0x9b98` | 800 bytes |
| SMU9 `Watermarks_t` candidate | `0x344` | `0x9eb8` | 124 bytes |

`firmware.smu9` reports 422 individual PowerPlay fields and 40 watermark
fields. The PowerPlay candidate contains socket power `110 W`, TDC `300 A`,
EDC encoding `0`, edge thermal limit `85 °C`, HBM thermal limit `95 °C`, and
all eight ACG frequencies `300, 560, 775, 991, 1138, 1269, 1350, 1500 MHz`.
The eight frequencies agree exactly with the separate PowerPlay 8.1 GFXCLK
dependency rows after converting units. The ABI names the memory fields
`NumMemoryChannels` and `MemoryChannelWidth`; their ROM values are `16` and
`2048`. The pinned driver derives its live fields from the Data Fabric
register and a channel lookup. The ABI correlation alone does not establish
physical channel topology or the values the running driver will upload.

`vega10_init_smc_table` builds the host PowerPlay table and transfers it to
the SMC. The legacy driver builds watermark updates from display-manager
clock ranges. The reviewed source does not establish a path from this
ROM-resident 3.1 candidate to that host upload. Earlier firmware consumption,
the remaining wrapper bytes, omission behavior and the SMU's eventual
admission of operating points remain `UNKNOWN`. The contents are reported
as `ABI_CORRELATED` and excluded from the edit engine. [Vega 10 hwmgr](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_hwmgr.c), [Vega 10 SMU transfer](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/smumgr/vega10_smumgr.c)

```sh
python3 -m firmware.smu9 firmware/reference/mi25-community.local.rom
```

The checked header SHA-256 values from Linux commit
`adc218676eef25575469234709c2d87185ca223a` are
`c5c7b206334a31ea786bf2abc17c970d53a8de88420d38e916a016e4dc04cbc9`
for `smu9_driver_if.h` and
`979c1d6af0c472ba23da350ff7961e7a1515620bf131513c74c483daa86ce124`
for `smu9.h`. With both files in the same directory, the ABI probe compiles
and exercises the size and offset assertions without GPU access.

```sh
cc -std=c11 -Wall -Wextra -Werror -I /path/to/pinned/headers \
  firmware/analysis/phase3/check-smu9-abi.c -o /tmp/vegarevive-smu9-abi
/tmp/vegarevive-smu9-abi
```

## Phase 4 Linux SMC artifacts and mailbox path

The local Ubuntu `linux-firmware` package contains separate Vega10 SMC
and ACG SMC payloads. Both decode as header 1.0, IP 9.0, payload offset
`0x100`, load address `0x20000`, and payload size `0x40200`. The
stored CRC wire values differed from an IEEE CRC of the declared
payload span. The report preserves both values and leaves checksum
coverage and signature trust unconfirmed.

The MI25 sample has a signed PSP-directory region at ROM `0xa0000`,
entry type byte `0x06`. Thirty-one aligned, non-padding 256-byte
blocks match the local standard SMC payload and 54 match the ACG
variant. The full blob identity differs. This is evidence of a
related SMC-family image. The discrete GPU entry-type semantics and
onboard selection still need independent confirmation. No comparable
aligned regions were found in the reviewed WX9100 inventory. The
pinned Linux CGS path selects the standard external SMC blob for both
reference PCI IDs. Its ACG selection is limited to device `0x687f`
and revisions `0xc0`, `0xc1`, or `0xc3`. The aligned comparisons
therefore provide firmware-family evidence independent of Linux
loader selection. [Pinned CGS loader](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/amdgpu_cgs.c#L397-L405)

The pinned kernel's regular SMU9 path uses MP1 C2PMSG 66 for message,
82 for parameter/readback and 90 for response. The `pp_one_vf` path
uses 101, 102 and 103. The two send functions log responses other than
1 and then return zero. The ordinary PowerPlay upload writes DMA
address high and low through messages `0x09` and `0x0a` and issues
`0x0e` to transfer from driver memory to SMU. The report links the
source-defined soft clock index and PPT messages. This evidence helps
separate a successful host return from an independently observed
hardware response. Runtime use of the ROM's ATOM SMC DPM 3.1 table
and the UMC PHY bit meaning remain UNKNOWN.
[SMU reconstruction report](../firmware/analysis/phase4/smu-runtime.json)
