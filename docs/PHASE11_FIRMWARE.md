# Phase11 three-ROM firmware findings

The supplied `AMD.WX9100-padded.rom` contains a different WX9100 revision.
It is not the earlier WX9100 image with padding appended. All three inputs
were read without alteration. Complete file-offset comparison is available;
semantic interpretation remains limited to decoded structures and the
specifically examined GOP procedures. No firmware ran on a GPU.

## Input identity and exhaustive comparison

| Input label | Bytes | SHA-256 |
|---|---:|---|
| Earlier WX (`wx`) | 262144 | `2008f3ee301577348e030fe1d746b22a8a40cba35cc0439580aa64ea9de5837a` |
| Supplied WX (`wx_padded`) | 1048576 | `f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779` |
| Community MI25 (`mi25`) | 1048576 | `9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26` |

The earlier/supplied WX comparison finds 113036 identical and 149108 changed
bytes in the first 262144 bytes. Every byte in the supplied WX extension
`[0x40000,0x100000)` was counted: all 786432 are `00`. That extension's SHA-256
is `599c1bb5ffd4b87229a81958f33f1060821cd01cd7aa7ccafa0d862f4522f3f6`.
This establishes its contents, not whether a board accepts the image size or
whether the extension can be discarded when writing physical flash.

| Pair | Identical bytes | Modified bytes | Bytes present only on right | Changed/one-sided decoded fields |
|---|---:|---:|---:|---:|
| Earlier WX / supplied WX | 113036 | 149108 | 786432 | 72 |
| Earlier WX / MI25 | 105863 | 156281 | 786432 | 470 |
| Supplied WX / MI25 | 541077 | 507499 | 0 | 475 |

Byte runs cover every file offset. Relocated tables can produce many changed
file-offset bytes while retaining identical contents. Semantic counts include
overlapping catalog regions, structural offsets and one-sided fields; they
are decoder observations, not counts of independent behaviors or unknown-byte
coverage. The reports omit copied raw ROM chunks.

## Differences that affect assumptions

| Observation | Earlier WX | Supplied WX | MI25 reference |
|---|---|---|---|
| PCI vendor/device | `1002:6861` | `1002:6861` | `1002:6860` |
| Subsystem vendor/device | `1002:0c1e` | `103c:0b0f` | `1002:0c35` |
| Configuration filename | `D0510100.110` | `D0510300.100` | `D0513500.Q3D` |
| PCI image chain end | `0x19800` | `0x1a600` | `0xfc00` |
| EFI PCI span | 43520 | 47104 | No EFI PCI image |
| PSP entries | 11 | 12 | 23 |
| Declared display mask / path rows | `0x0ec8` / 9 | `0x0ec8` / 9 | `0` / 0 |
| PowerTune socket/battery/small limits | 170/170/170 W | 170/170/170 W | 110/110/110 W |
| Fan revision / no-fan bit | 12 / clear | 11 / clear | 12 / set |
| Highest GFX/MCLK decoded entries | 1500 / 945 MHz | 1500 / 945 MHz | 1500 / 945 MHz |
| UMC selector0 word | `0x0001b600` at `0x9906` | `0x00013600` at `0x98f6` | `0x00013600` at `0x9776` |

PowerTune values are table encodings, not measurements or confirmed applied
limits. The supplied WX's platform capabilities change from raw 64 to 72,
DCEF states decrease from four to three (highest 900 to 800 MHz), and the
decoded voltage regulator ID changes from 26 to 8. Display bracket connector
ordering also differs despite the same path count/mask. These observations
prevent treating it as the same board configuration or assuming a compatible
regulator, physical connector map or cooling system.

HBM vendor revision raw changes from `0xa2` to `0x00`. UMC ucode version changes
from 12969620 to 12969618 and length from 8153 to 8080 bytes. Neither identifies
the memory fitted to an actual card. The added PSP entry is type `0x12`
(decimal 18), with a 768-byte payload at `0x20900`; its observed `$PS1` header
has signed flag 1, encrypted flag 0 and signed-size raw 256. Entry order also
changes, so index differences alone do not identify a payload type change.

The selector0 difference relative to earlier WX is bit15, and the supplied WX
matches MI25 at that word. The existing command-hash-bound symbolic trace
reproduces its indirect request path. Physical register/PHY meaning, inherited
caller state, electrical consequences and a safe change remain UNKNOWN.

## New GOP evidence and the display question

The earlier GOP decompresses to 72520 bytes, SHA-256
`e941ec7b857c6b4581223a916375425bd306a60094f322501cc57756ad540100`.
The supplied WX GOP decompresses to 77536 bytes, SHA-256
`c1f6b85c3ff8f6ed79d6d00359bbcd484f2c51220153f8c88160d7cea182d58a`.
Both PE checksums pass; certificate trust is NOT_VERIFIED. The entry RVA changes
from `0x14e4` to `0x14d4`. The new binding at `0xb48` contains Supported `0x15b4`,
Start `0x17b8` and Stop `0x1d0c` pointers.

Retained REA 6.7.0 / Ghidra 12.1.4 Evidence supplies actual pseudocode and
assembly for entry, Supported, family check `0x6eb0` and range mapper `0x81fc`.
Their Evidence IDs and hashes are in the
[native receipt](../firmware/analysis/phase11/native-gop.json). Analysis was
static and source immutable; the owned native sessions were closed.

The examined 514-byte new Supported procedure validates the ROM pointer,
`AA55` and `PCIR` headers, then applies its marker/family tests and calls the
remaining-device-path helper. It lacks the earlier GOP Supported procedure's
ordinary-path check of object content revision >=4 plus zero device mask.
Assembly preserves the alternate ROM pointer branch at `0x1731`–`0x1759`
which Ghidra partially prunes as unreachable in pseudocode. This conclusion
is bounded to the examined procedure: it does not prove another procedure
never checks display data or that Start will succeed with an empty graph.

The new mapper reads six-byte records at `0x9f8`. Its first inclusive range is
`0x6860`–`0x687f` with family bytes `0x10,0x01`; the second is
`0x15d0`–`0x15ef`, followed by a zero terminator. Together with the family
check, these are static family candidates for both MI25 and WX9100 IDs.
They do not establish board initialization, display compatibility or driver
start. The old `ordinary_wx_gop_mask_gate` field remains explicitly scoped to
the earlier reference; it cannot describe the new GOP's admission behavior.

Mini DisplayPort wiring, AUX/HPD, EDID, link training, Windows admission,
Linux DRM and actual display output remain NOT_RUN. Mask-only admission or
transplant sufficiency has not been established for either GOP.

## Community performance and power research

The user reported stock 100 W, 23/24 GPU offload and 20.99 TG, versus WX 170 W,
24/24 GPU offload and 61.57 TG (boost 64 TG). These are USER_REPORTED claims,
not locally reproduced measurements. The retained Source B retrieval has the
forum title/metadata but returns a bot-check document instead of the post
body; its numbers are not independently certified. The supplied MI25 table
itself encodes 110 W, so the reported 100 W must not be substituted for its
raw bytes or a measured/applied power limit.

Changing offload coverage, workload/model, quantization, clocks, power,
driver/backend or software can change performance. These numbers therefore
do not isolate a firmware-only effect or certify a threefold firmware gain.

`python3 -m firmware.variants power-profiles` emits research rows for
100/150/170/200/230/250/300 W per card, corresponding to three-card GPU totals
300/450/510/600/690/750/900 W. Each is UNAPPROVED_RESEARCH_TARGET, with unknown
safe envelope, no applied limit or measurement, and no runtime write authority.
Optional paired host reserve/DC budget arguments reuse existing electrical
preview arithmetic. The earlier 150/175/200/250/300 W public profile contract
remains unchanged.

## Replay, receipts and remaining gates

Full reports remain outside Git at
`/srv/host/apps/rea/vegarevive-phase11/firmware/three-rom-reports-verified`.
The [comparison receipt](../firmware/analysis/phase11/comparison-receipt.json)
binds every generated file and current source/test modules by SHA-256. The
optional pinned `uefi-firmware==1.17` wheel was staged externally; its digest
matches the PyPI release metadata. The global Python environment was unchanged.

```sh
PYTHONPATH=/external/efi-dependency/site python3 -m firmware.variants compare \
  --wx /inputs/earlier-wx.rom --wx-padded /inputs/supplied-wx.rom \
  --mi25 /inputs/mi25.rom --decompress-efi --output /external/new-reports
PYTHONPATH=/external/efi-dependency/site python3 -m unittest discover \
  -s tests -p test_phase11_firmware.py -v
```

Verification: 11 Phase11 firmware tests pass, including both actual local-ROM
tests and fresh decompression of both GOPs. Earlier firmware regressions run
16 tests: 15 pass, one optional UPP source-checkout comparison is skipped.
Logs and exact commands are bound by the receipt. Byte-preservation checks
passed for all three inputs. This is component/offline evidence; wider suite,
SDK packaging and hardware qualification are separate validation levels.

No signed component was changed, and no flashable output or firmware binary
is added to Git. Checksums do not establish PSP cryptographic trust. Safe
electrical envelopes, real regulator/VRAM/board identity, recovery readiness,
applied power/clocks, three-card thermals and synchronized workload/telemetry
must be established on the attended target before any such outcome can be
claimed. Stock, Pro, Hybrid and Universal remain research foundations without
a certified production winner.
