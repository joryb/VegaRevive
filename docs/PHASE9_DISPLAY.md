# Phase 9 display reconstruction and attended first-boot procedure

Status: offline tooling and synthetic/static tests PASS. Physical Mini DisplayPort,
UEFI POST, Linux pixels, Windows pixels and link-training execution are NOT_RUN.
The supplied MI25 community ROM is a comparison reference, not a verified backup
of either physical card. No ROM image is generated and no hardware write is
implemented by these tools.

## Source-backed findings

The inputs remain the WX9100 ROM SHA-256
`2008f3ee301577348e030fe1d746b22a8a40cba35cc0439580aa64ea9de5837a`
and MI25 community reference
`9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26`.
Both contain DisplayObjectInfo revision1.4 and GPIO lookup revision2.1.

| Reference | Display table offset | Bytes | Mask | Raw paths | Linux connector candidates |
|---|---:|---:|---:|---:|---:|
| MI25 community |37948|8|0|0|0|
| WX9100 |38042|313|3784 (`0x0ec8`)|9|6|

The pinned Linux consumer counts paths with nonzero `encoderobjid`; the last
three WX paths are generic objects with encoder0. Nine configured paths therefore
do not mean nine connectors. The parser and compatibility analyzer preserve the
distinction. Source: [bios_parser_get_connectors_number and connector/source
lookup](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/display/dc/bios/bios_parser2.c#L138-L304).

The six logical WX DisplayPort paths reference:

| WX path | Path offset | I²C ID | I²C field offset | HPD UID | HPD field offset |
|---|---:|---:|---:|---:|---:|
|0|38050|`0x90`|38196|1|38200|
|1|38066|`0x91`|38205|2|38209|
|2|38082|`0x94`|38214|5|38218|
|3|38098|`0x95`|38223|6|38227|
|4|38114|`0x92`|38232|3|38236|
|5|38130|`0x93`|38241|4|38245|

Every referenced HPD and DDC GPIO assignment exists with identical decoded
register-index/shift fields in the examined MI25 GPIO table. The MI25 retains
the six GPIO UIDs1–6 and eight hardware-I²C encodings`0x90`–`0x97` even though it
has no declared display paths. This is a useful static dependency match; it
does not prove traces, pull-ups, HPD polarity, AUX wiring or display PHY support
on D05133. `plugin_pin_state` is firmware configuration, not a live monitor
presence reading.

The Linux parser extracts hardware assist from bit7, engine ID from bits4–6
and lane selection from bits0–3. It resolves the I²C encoding through the GPIO
table. The DDC service uses the decoded line for GPIO/DDC selection and the link
encoder's channel. The analyzer reports these logical dependencies without
converting them into a physical Mini DisplayPort number or asserting a working
AUX channel. The pinned consumers apply `le16_to_cpu` to the declared uint32
GPIO register-index member; both the full raw value and consumer low16 value are
preserved without guessing an MMIO register meaning.
[I²C/HPD consumers](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/display/dc/bios/bios_parser2.c#L395-L718),
[DDC construction](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/display/dc/link/protocols/link_ddc.c#L108-L146),
[encoder channel selection](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/display/dc/link/link_factory.c#L407-L446).

Object IDs use the version-matched `ObjectID.h` masks and values: type mask
`0x7000`, instance mask`0x0700`, ID mask`0x00ff`, DisplayPort ID`0x13`. Reserved
bits remain unknown and block selected-path proposals. The unrelated legacy
`displayobject.h` definitions differ and are not silently substituted.
[Object encodings](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/radeon/ObjectID.h#L118-L160).

The native6860 PCI entry maps to CHIP_VEGA10 in the pinned kernel. The inspected
DC admission code has compile-time DC support, `amdgpu.dc`, virtual-display and
harvest-DMU conditions rather than an explicit6860 exclusion. This is a bounded
source observation, not proof that the physical MI25 display engine is intact
or admitted. [PCI entry](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/amdgpu_drv.c#L2019),
[DC admission](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/amdgpu_device.c#L3764-L3827).

## GOP, Linux and Windows are separate initialization branches

The retained REA evidence remains authoritative for the audited extracted WX
GOP: family matching includes both investigated PCI IDs, while ordinary ROM
initialization rejects the zero display-device mask. Clearing that one predicate
does not supply missing connector/encoder/HPD/DDC declarations. The unchanged
donor's PCI image ID, capacity, image-chain admission, authorization/integrity and
layout remain distinct transplant dependencies.

The graph associates GOP with UEFI POST. It does not make WX firmware or GOP a
prerequisite for native Linux compute or assume GOP is mandatory for Linux KMS.
Windows initialization remains independently unresolved; an INF match or WARP
result is not physical AMD display evidence.

No new native decompilation was performed. The connected native provider version
mismatch reported during this session prevented reuse of the installed engine;
retained Phase3 exports were reused without changing REA configuration. Relevant
records include`ev_2a7baed8b631e2be970f13e5f2514f2d70f2b135a0a2b5d50ae3e9df692e4108`
(ordinary GOP gate),`ev_09ecfff3f0e0b04972bf078ac02860b5697072213226ffe6a98fe492613bf2c3`
and`ev_c55bd934dc7ed5bdaf2962a395a8d692e482e021713d8531350b5487b778d801`
(device/family predicate). Source digests are retained in
`firmware/analysis/phase9/display-sources.json`.

Ten display-related ATOM master-command aliases are joined to their exact parsed
indices, offsets, revisions and byte hashes. Nine non-ASIC command tables match
byte for byte between the inputs, including DIG encoder/transmitter, pixel/DCE
clock, CRTC, I²C/AUX and clock-info interfaces. ASICInit differs377 versus368 bytes.
Identical command bytes do not establish identical data dependencies, initial
register state, firmware admission or runtime behavior. The command namespace
is ATOMBIOS master tables; these indices are not SMU mailbox message IDs.

## Executable offline tools

```sh
python3 -m firmware.display_compat inspect ROM
python3 -m firmware.display_compat compare MI25_ROM WX9100_ROM
python3 -m firmware.display_compat candidate MI25_ROM WX9100_ROM \
  --path-index 0 --mode mask-only --expected-base-sha256 ORIGINAL_SHA256
python3 -m firmware.display_compat candidate MI25_ROM WX9100_ROM \
  --path-index 0 --mode single-path --expected-base-sha256 ORIGINAL_SHA256
python3 -m unittest discover -s tests -p test_phase9_display.py -v
```

The mask-only preview has reversible expected-original bytes but explicitly
reports that Linux would still have zero connector candidates in the examined
MI25 reference. The single-path mode constructs a40-byte *table-only research
payload*: eight-byte header, one16-byte path, nine-byte DDC/HPD chain and seven-byte
encoder-capability chain. Original base header and donor path reserved bytes are
copied unchanged. Pointer rebasing and all known field transformations include
source offsets, original/proposed values and payload offsets. No destination ROM
offset is selected and no flashable ROM is written.

Forty bytes exceed the original eight-byte table allocation. No spare range,
safe relocation, master-table update, checksum/integrity coverage or physical
route has been established. All six donor paths therefore remain equally
unqualified hypotheses; no physical port is selected. The result always says
BLOCKED, production_qualified=false and image_generation=DISABLED. Unknown
records, reserved object-ID bits, source hash/value mismatches, malformed
references and unsupported structure revisions fail closed.

Saved outputs are `display-comparison.json`, `display-candidates.json` and
`display-verification.json` under `firmware/analysis/phase9/`. The first two can be
reproduced from the supplied local inputs. Proprietary ROM binaries remain
outside Git. Candidate payloads are not accepted as ordinary mutation manifests.

## Read-only first-boot display inventory

After the consolidated Stock prerequisites, run this on the future workstation
with the actual independently bound PCI BDF:

```sh
python3 -m validation.display ACTUAL_PCI_BDF > stock-display-inventory.json
```

This collector binds the selected PCI subtree to its own DRM card, class entry,
PCI back-pointer and connectors. It rejects cross-device, stale and duplicate
identities, refuses attribute symlinks/nonregular files and bounds reads. It
collects exposed status, enabled/DPMS state, modes and EDID. EDID validation
checks the base header, exact128-byte block/extension count and every checksum.
It does not open GPU device nodes, invoke modesetting, access MMIO/debugfs,
trigger detection or require KFD access. Missing data stays unavailable. Valid
EDID alone does not prove DP link training or visible pixels, and a sysfs DP-1
name is not asserted to be one of the WX firmware paths.

### Attended hardware sequence — all stages currently NOT_RUN

1. Complete per-card identity, power connector, forced-airflow and recovery
   prerequisites in `FIRST_BOOT_RUNBOOK.md`. Keep the diagnostic GPU available.
   Obtain three independently matching full-capacity SPI reads and archive the
   board-specific hash before any future firmware experiment. Do not treat a
   community dump or sysfs version string as that original backup.
2. With original firmware, record motherboard/BIOS version, UEFI versus legacy
   boot mode, display priority and the monitor/cable/adapter used. Observe POST,
   firmware setup and GRUB separately. A failed boot-display observation is not
   automatically a failed Linux compute device.
3. Boot stock Linux and collect PCI/AMDGPU initialization, per-device DRM/KFD
   access and the read-only connector inventory above. If no connector is
   exposed, record that result without enabling arbitrary driver flags or
   changing firmware. Save kernel logs containing the selected BDF and
   AMDGPU/DRM/HPD/AUX/EDID messages with the existing diagnostics tooling.
4. Attach the known-working display setup to the confirmed physical Mini
   DisplayPort. Take before/after inventory snapshots during attended hot-plug.
   Record connector status changes, EDID identity/checksum and available modes.
   Preserve absent/error results. Do not infer electrical pinouts or physical
   port mappings from enum order.
5. If the existing desktop exposes a monitor, record selected mode, refresh,
   hot-plug behavior and visible output manually. Link training requires its own
   driver diagnostic/log evidence; valid EDID, enabled=true or application
   startup alone cannot pass this stage. No automated mode change is implemented.
6. Under Windows, follow `WINDOWS_HARDWARE_VALIDATION.md`: bind Device Manager
   hardware/revision/subsystem IDs and errors to the selected board, then record
   the exact original signed driver, SetupAPI decisions, DXGI adapter and monitor
   associations. Distinguish the diagnostic GPU's display from MI25. Test WDDM,
   monitor enumeration, visible output and physical compute independently.
7. Repeat the complete stock observations independently for every card. Runtime
   inference or a working monitor on another card grants no display qualification
   to this one. Original firmware remains installed during initial commissioning.

Future Pro/Hybrid/Universal display evaluations need independently reviewed
board routing evidence, original backups, recovery capability and explicit
generation/write authorization. They are not authorized by this runbook or by
the offline candidate JSON. Stock, Pro, Hybrid and Universal have no physical
display winner at this stage.
