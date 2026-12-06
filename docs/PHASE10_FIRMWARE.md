# Phase10 firmware reconstruction and optimization

This session adds operational native analysis and two read-only ROM analyses:
integrity-range intersections and a command-hash-bound symbolic UMC path. It
reuses the existing422 PowerPlay/40 watermark fields,572 shared decoder
agreements,96 SMU command inventory,179 AVFS fields and26 ROM-to-driver consumer
bindings per reference. Those are earlier results, not newly decoded fields.

## UMC conditional consumer trace

Both reference ROMs contain the identical238-byte ATOM command0x12, revision1.1,
SHA-256 `a81581ee4a0e6d17d1801a64942bc29419566060eec4acb2140004ec55c2834c`.
It is at WX0xbea6 and MI250xc178. Its actual instructions select MMIO mode,
test the descriptor's high byte, and route the indirect case through0x15c88
and0x15c89. The existing VRAM_Info2.3 parser supplies17 register/value pairs.
The new tool verifies this exact command body and revision before tracing.

```sh
python3 -m firmware.coverage umc-trace REFERENCE.rom
python3 -m firmware.coverage integrity REFERENCE.rom --offset 0x9906 --size 4
python3 scripts/replay-phase10-firmware.py --wx WX.rom --mi25 MI25.rom \
  --output /external/new-firmware-replay
```

The differing selector0 value is WX0x0001b600 at0x9906 and MI250x00013600
at0x9776, a bit15 difference. Trace rows preserve original field offsets,
width, little-endian encoding, source references and raw units. Command0x12's
symbolic bus requests for this record, **conditional on inherited reg_block0**,
are `(reg0,0x57220),(reg1,0),(reg0,0x57224),(reg1,value)`.
Pinned `atom_put_dst` adds the inherited register block and shifts writes to
register0 by2; `cail_reg_write` sends that request through AMDGPU's MMIO
accessor. This explains address encoding, not the physical selector's meaning.
The actual caller state and selected block remain unresolved in this bounded
trace. No registers are read or written by the tool.

The [pinned source lock](../firmware/analysis/phase10/source-lock.json) records
the Linux commit, original URLs, file hashes and lengths. Relevant consumers
are `atom_op_setport`, `atom_put_dst`, `atom_execute_table_locked` and
`cail_reg_write`; the command's original disassembly is retained alongside
prior research. Published UMC6.0 definitions examined here cover error fields,
not this PHY selector. Neither GC9 definitions nor the UMC base address alone
establish selector0 bit15 semantics. Meaning remains UNKNOWN; preserve it.

## Integrity coverage

The new mapper reuses existing bounded parsing and reports every ATOM table's
overlap with legacy sum8, PSP directory Fletcher32 and PSP payload candidates.
Both ROMs have valid examined legacy and directory checksums. Their PSP type4
entries alias the legacy ROM, including display, PowerPlay and PHY tables.
Consequently these tables cannot be described as outside PSP involvement just
because they occur before the separate executable payloads.

WX has11 PSP entries; the MI25 reference has23. MI25 type6 describes a263,168
byte region at0xa0000 with a `$PS1` header, signed_flag_raw1, encrypted_flag_raw0
and signed_size_raw262144. These are observed header encodings. The signed-size
field is not promoted to an authenticated-range definition. The parser does
not verify a signature or establish whether a legacy alias is authenticated.
Cryptographic coverage stays UNKNOWN for every queried table, including ranges
with no observed payload overlap. Checksum validity never grants mutation or
hardware compatibility. No signed executable component was altered.

## GOP/display

The new12.1.4 MCP analysis reproduces the ordinary-ROM display gate at0x174c:
object content revision>=4 followed by zero device mask blocks that ordinary
path's admission. Assembly retains the alternate pointer branch0x179c–0x17c5,
despite the decompiler removing part of it as unreachable. Existing saved
family-check and display-table evidence remains applicable: both PCI families
are candidates, MI25 has zero declared paths/mask, WX has configured paths,
and AUX/I2C command equality does not establish connector wiring.

Physical Mini DisplayPort routing, AUX/HPD observations, EDID, link training,
Linux DRM and Windows driver admission remain NOT_RUN. Changing only the mask
has not been shown sufficient. Use `python3 -m validation.display ACTUAL_BDF`
on the attended target after Stock commissioning, with the existing Phase9
minimal-path proposal and recovery gates. No new transplant is authorized.

## SMC/SMU and branch decisions

The MI25 SMC_DPM3.1 wrapper/table offsets and candidate PPTable/Watermarks
remain structurally known. A direct ROM3.1 consumer is unresolved. The pinned
Vega10 driver constructs and transfers its own SMU table; a separate helper's
4.1 cast cannot establish consumption of3.1. Newly operational x86_64 GOP
decompilation does not prove the instruction set or load map of SMU9 firmware.
Other devices' SMU reverse-engineering projects are leads, not evidence of
Vega10 architecture or compatible command IDs. This session does not claim a
new SMU admission rule, PHY bit meaning or firmware signature boundary.

| Foundation | Source-backed optimization route | Unresolved admission |
|---|---|---|
| Stock | Existing guarded sysfs capability discovery, offline PowerPlay previews and package-power request path | Board-safe ranges, requested/applied clocks and voltages, actual socket/board power |
| Pro | WX GOP/display and different clock/power/fan configuration as research candidates | MI25 wiring, board initialization, electrical dependencies, physical driver start |
| Hybrid | Existing dependency-aware independently selectable module plans | Integrity coverage, relocation, module interaction and original per-card configuration |
| Universal | Existing native-ID signed Windows candidates before identity changes | Exact revision matching, target signature policy, WDDM/compute initialization |

The150/175/200/250/300W rows in `validation.platform power-preview` remain
unapproved arithmetic. Existing reversible offline field previews remain
functional; no newly justified PHY/SMC/display executable modification is
admitted. Runtime controls precede permanent changes. Firmware, voltage,
clock, thermal/current protection and live power changes were not performed.
No foundation is selected as a production winner.
