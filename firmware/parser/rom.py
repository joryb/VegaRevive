"""Bounds-checked, read-only PCI/ATOMBIOS parser for Vega 10 ROMs."""

from hashlib import sha256
from struct import iter_unpack

from .layouts import (
    COMMAND_NAMES, DATA_NAMES, FIXED, PP_FAN_GAINS, PP_NAMES, PP_RECORDS, PP_RECORD_REVISIONS,
    PP_TUNE_COMMON, SOURCES,
)

MAX_ROM_BYTES = 16 * 1024 * 1024
COVERAGE_SOURCE = SOURCES["bytes"]
WIDTHS = {"u8": 1, "u16": 2, "u32": 4, "u64": 8}


class RomError(ValueError):
    """Malformed or unsupported ROM structure."""


def width(kind):
    if kind in WIDTHS:
        return WIDTHS[kind]
    if kind.startswith("ascii"):
        return int(kind[5:])
    if kind.startswith("hex"):
        return int(kind[3:])
    raise ValueError(kind)


class Region:
    """Read a bounded slice using absolute source offsets."""

    def __init__(self, data, start, size, name, source):
        if start < 0 or size < 0 or start + size > len(data):
            raise RomError(f"{name}: out of bounds at {start:#x} (+{size:#x})")
        self.data = data
        self.start = start
        self.size = size
        self.name = name
        self.owner = name
        self.source = source
        self.fields = {}
        self.children = []
        self.covered = []

    def read(self, relative, size):
        if relative < 0 or size < 0 or relative + size > self.size:
            raise RomError(f"{self.name}: field at {self.start + relative:#x} (+{size:#x}) exceeds region")
        return self.data[self.start + relative:self.start + relative + size]

    def number(self, relative, size):
        return int.from_bytes(self.read(relative, size), "little")

    def field(self, name, relative, kind, unit=None, source=None, confidence="high"):
        size = width(kind)
        raw = self.read(relative, size)
        if name == "_":
            return None
        if kind in WIDTHS:
            value = int.from_bytes(raw, "little")
        elif kind.startswith("ascii"):
            value = raw.split(b"\0", 1)[0].decode("ascii", "backslashreplace")
        else:
            value = raw.hex()
        self.covered.append((relative, relative + size))
        self.fields[name] = {
            "offset": self.start + relative, "size": size, "data_type": kind,
            "value": value, "source_reference": source or self.source, "confidence": confidence,
            "original_value": value, "proposed_value": None, "structure_owner": self.owner,
            "dependencies": [], "potential_consequences": [],
            "validation_status": "VERIFIED" if confidence == "high" else "UNKNOWN",
            "unit": unit,
        }
        if name == "clock" or (unit == "10kHz" and name.startswith(("boot_", "max_od_"))):
            self.fields[name].update(dependencies=["clock domain", "voltage and SMU policy"],
                                     potential_consequences=["higher power", "throttling", "incorrect computation"])
        return value

    def layout(self, relative, spec):
        for token in spec.split():
            name, kind, *unit = token.split(":")
            self.field(name, relative, kind, *unit)
            relative += width(kind)
        return relative

    def sub(self, relative, size, name, source=None):
        self.read(relative, size)
        region = Region(self.data, self.start + relative, size, name, source or self.source)
        region.owner = f"{self.owner}/{name}"
        self.children.append(region)
        self.covered.append((relative, relative + size))
        return region

    def result(self):
        gaps = []
        covered_end = 0
        for begin, end in sorted(self.covered + [(self.size, self.size)]):
            if begin > covered_end:
                raw = self.read(covered_end, begin - covered_end)
                gaps.append({
                    "offset": self.start + covered_end, "size": len(raw),
                    "data_type": "unknown_bytes", "value": None, "sha256": sha256(raw).hexdigest(),
                    "source_reference": COVERAGE_SOURCE, "confidence": "unknown",
                    "structure_owner": self.owner, "original_value": None, "proposed_value": None,
                    "dependencies": [], "potential_consequences": [], "unit": None,
                    "validation_status": "UNKNOWN",
                })
            covered_end = max(end, covered_end)
        return {
            "name": self.name, "offset": self.start, "size": self.size,
            "sha256": sha256(self.read(0, self.size)).hexdigest(), "fields": self.fields,
            "children": [c.result() for c in self.children], "unknown_ranges": gaps,
        }


def common(region):
    region.layout(0, "table_size:u16 format_revision:u8 content_revision:u8")
    return region.number(2, 1), region.number(3, 1)


def pci_images(data):
    offset = 0
    images = []
    while True:
        remaining = Region(data, offset, len(data) - offset, "pci_candidate", SOURCES["pci"])
        if remaining.read(0, 2) != b"\x55\xaa":
            raise RomError(f"PCI image at {offset:#x} has no 55AA signature")
        pcir_at = remaining.number(24, 2)
        if pcir_at < 26 or remaining.read(pcir_at, 4) != b"PCIR":
            raise RomError(f"PCI image at {offset:#x} has invalid PCIR pointer")
        length = remaining.number(pcir_at + 16, 2) * 512
        pcir_size = remaining.number(pcir_at + 10, 2)
        if pcir_size < 24 or length < pcir_at + pcir_size:
            raise RomError(f"PCI image at {offset:#x} has invalid PCIR/image lengths")
        im = Region(data, offset, length, f"pci_image[{len(images)}]", SOURCES["pci"])
        im.field("signature", 0, "hex2")
        im.field("pcir_offset", 24, "u16")
        pcir = im.sub(pcir_at, pcir_size, "pcir")
        pcir.layout(0, "signature:ascii4 vendor_id:u16 device_id:u16")
        pcir.layout(10, "structure_length:u16 revision:u8 class_code:hex3 image_blocks:u16 "
                        "code_revision:u16 code_type:u8 indicator:u8")
        kind = pcir.number(20, 1)
        detail = {"code_type": kind, "last_image": bool(pcir.number(21, 1) & 0x80)}
        if kind == 0:
            im.field("initialization_blocks", 2, "u8")
            im.field("entry_instruction_bytes", 3, "hex3")
            span = im.number(2, 1) * 512
            if not span or span > length:
                raise RomError("legacy checksum span exceeds PCI image")
            detail["checksum"] = {
                "offset": offset, "size": span, "data_type": "derived_sum8", "value": sum(im.read(0, span)) % 256,
                "source_reference": SOURCES["pci"], "confidence": "high",
            }
            detail["checksum"]["valid"] = detail["checksum"]["value"] == 0
            if im.number(3, 1) == 0xE9:
                rel = int.from_bytes(im.read(4, 2), "little", signed=True)
                detail["entry_jump_target"] = {
                    "offset": offset + 3, "size": 3, "data_type": "x86_rel16_jump_target",
                    "value": offset + ((6 + rel) & 0xffff), "source_reference": COVERAGE_SOURCE,
                    "confidence": "high",
                }
        elif kind == 3:
            if im.number(4, 4) != 0xEF1:
                raise RomError(f"EFI image at {offset:#x} has invalid EFI signature")
            im.layout(2, "initialization_blocks:u16 efi_signature:u32 subsystem:u16 machine:u16 compression_type:u16")
            payload = im.field("efi_image_offset", 22, "u16")
            if payload < pcir_at + pcir_size or payload >= length:
                raise RomError("EFI payload overlaps PCIR or lies outside its image")
            compression = im.number(12, 2)
            if compression == 1:
                compressed = im.number(payload, 4)
                original = im.number(payload + 4, 4)
                if not compressed or not 0 < original <= MAX_ROM_BYTES:
                    raise RomError("invalid EFI decompression lengths")
                stream = im.sub(payload, compressed + 8, "uefi_compressed_payload")
                stream.layout(0, "compressed_size:u32 original_size:u32")
            else:
                stream = im.sub(payload, length - payload, "uefi_payload")
            detail["efi_payload"] = {"offset": stream.start, "size": stream.size, "compression_type": compression}
        images.append({**detail, **im.result()})
        offset += length
        if detail["last_image"]:
            return images


def fixed_table(table, index, revision):
    symbol, spec = FIXED[(index, *revision)]
    table.source = SOURCES["atom"] + "#" + symbol
    table.layout(4, spec)


def records(table, position, count, name, spec):
    record_size = sum(width(token.split(":")[1]) for token in spec.split())
    table.read(position, count * record_size)
    for index in range(count):
        child = table.sub(position + index * record_size, record_size, f"{name}[{index}]")
        child.layout(0, spec)


def decode_powerplay(table):
    header_size = table.number(5, 2)
    if not 86 <= header_size <= table.size:
        raise RomError("Vega 10 PowerPlay header size is outside its table")
    table.source = SOURCES["ppt"]
    end = table.layout(4, "table_revision:u8 header_size:u16 golden_ppid:u32 golden_revision:u32 format_id:u16 "
                       "platform_caps:u32 max_od_engine_clock:u32:10kHz max_od_memory_clock:u32:10kHz "
                       "power_control_limit:u16 ulv_voltage_offset:u16:mV ulv_smnclk_did:u16 ulv_mp1clk_did:u16 "
                       "ulv_gfxclk_bypass:u16 gfxclk_slew_rate:u16 gfx_voltage_mode:u8 soc_voltage_mode:u8 "
                       "uclk_voltage_mode:u8 uvd_voltage_mode:u8 vce_voltage_mode:u8 mp0_voltage_mode:u8 "
                       "dcef_voltage_mode:u8")
    pointers = {}
    for index, name in enumerate(PP_NAMES):
        pointer = table.field(name + "_offset", end + 2 * index, "u16")
        if name == "reserved":
            continue
        if pointer:
            if not header_size <= pointer < table.size:
                raise RomError(f"PowerPlay {name}: invalid subtable pointer {pointer:#x}")
            if pointer in pointers.values():
                raise RomError(f"PowerPlay {name}: aliased subtable pointer {pointer:#x}")
            pointers[name] = pointer
    bounds = sorted(set(pointers.values()) | {table.size})
    for name, start in pointers.items():
        sub = table.sub(start, next(stop for stop in bounds if stop > start) - start, name)
        version = sub.field("revision", 0, "u8")
        if name == "fan" and version in (10, 11, 12):
            if version == 10:
                spec = "output_sensitivity:u16 max_rpm:u16:RPM throttling_rpm:u16:RPM acoustic_limit_raw:u16 "
            else:
                spec = "output_sensitivity:u16 acoustic_limit:u16:RPM throttling_rpm:u16:RPM "
            spec += PP_FAN_GAINS
            if version >= 11:
                spec += " fan_parameters:u8 fan_min_rpm_raw:u8 fan_max_rpm_raw:u8"
            if version >= 12:
                spec += " multi_gpu_throttling_rpm:u16:RPM"
            sub.layout(1, spec)
        elif name == "thermal_controller" and version == 1:
            sub.layout(1, "controller_type:u8 i2c_line:u8 i2c_address:u8 fan_parameters:u8 "
                          "fan_min_rpm:u8:100RPM fan_max_rpm:u8:100RPM flags:u8")
        elif name == "power_tune":
            spec = PP_TUNE_COMMON
            if version == 5:
                spec += (" liquid1_i2c_address:u8 liquid2_i2c_address:u8 vr_i2c_address:u8 plx_i2c_address:u8 "
                         "liquid_i2c_scl:u8 liquid_i2c_sda:u8 vr_i2c_scl:u8 vr_i2c_sda:u8 "
                         "plx_i2c_scl:u8 plx_i2c_sda:u8 edge_limit:u16:C")
            elif version in (6, 7):
                spec += (" liquid1_i2c_address:u8 liquid2_i2c_address:u8 liquid_i2c_line:u8 "
                         "vr_i2c_address:u8 vr_i2c_line:u8 plx_i2c_address:u8 plx_i2c_line:u8 edge_limit:u16:C")
                if version >= 7:
                    spec += " boost_start_temp:u16:C boost_stop_temp:u16:C boost_clock:u32"
            else:
                continue
            sub.layout(1, spec)
        elif name == "gfxclk" or name in PP_RECORDS:
            if name == "gfxclk":
                sub.source = SOURCES["ppt_driver"] + " (get_gfx_clk_voltage_dependency_table)"
                spec = "clock:u32:10kHz voltage_index:u8 cks_offset_disable_raw:u16 avfs_offset_raw:u16"
                if version == 1:
                    spec += " acg_enable:u8 _:hex3"
                elif version != 0:
                    continue
            elif version in PP_RECORD_REVISIONS[name]:
                spec = PP_RECORDS[name]
            else:
                continue
            count = sub.field("entry_count", 1, "u8")
            records(sub, 2, count, "entry", spec)


def decode_vram(table):
    pointers = "mem_adjust mem_clk_patch mc_adjust_pertile mc_phyinit dram_data_remap tmrs_seq post_ucode_init".split()
    positions = {}
    for index, name in enumerate(pointers):
        relative = table.field(name + "_offset", 4 + 2 * index, "u16")
        if relative:
            if relative in positions.values():
                raise RomError(f"{name}: aliased VRAM subtable pointer {relative:#x}")
            positions[name] = relative
    table.layout(20, "module_count:u8 umcip_min_ver:u8 umcip_max_ver:u8 mc_phy_tile_num:u8")
    cursor = 24
    stop = min(positions.values(), default=table.size)
    for index in range(table.number(20, 1)):
        length = table.number(cursor + 20, 2)
        if length < 52 or cursor + length > stop:
            raise RomError(f"VRAM module {index}: invalid record span")
        module = table.sub(cursor, length, f"module[{index}]")
        module.layout(0, "memory_size:u32:MB channel_enable:u32 max_memory_clock:u32:10kHz _:hex6 "
                         "memory_voltage_raw:u16 module_size:u16 external_memory_id:u8 memory_type:u8 "
                         "channel_count:u8 channel_width_raw:u8 density_raw:u8 tuning_set_id:u8 "
                         "vendor_revision_raw:u8 refresh_rate_raw:u8 hbm_vendor_revision_raw:u8 _:u8 "
                         "dram_part_number:ascii20")
        if module.fields["memory_type"]["value"] == 0x60:
            module.fields["memory_type"]["interpretation"] = "HBM2"
        cursor += length
    bounds = sorted(set(positions.values()) | {table.size})
    for name, offset in positions.items():
        if not cursor <= offset < table.size:
            raise RomError(f"{name}: invalid VRAM subtable pointer")
        sub = table.sub(offset, next(x for x in bounds if x > offset) - offset, name)
        if name not in ("mem_adjust", "mem_clk_patch", "mc_adjust_pertile", "mc_phyinit", "post_ucode_init"):
            continue
        count = sub.field("umc_register_count", 0, "u16")
        if not count:
            continue
        records(sub, 4, count, "register", "encoded_register:u32")
        # The packed block describes one ID word and N data words. Keep the
        # register addresses and values as raw encodings and never assign timings.
        offset = 4 + 4 * count
        stride = 4 * (count + 1)
        block = 0
        while offset + stride <= sub.size and sub.number(offset, 4):
            settings = sub.sub(offset, stride, f"settings_candidate[{block}]")
            settings.field("encoded_block_id", 0, "u32", confidence="medium")
            for index in range(count):
                settings.field(f"register_value[{index}]", 4 + 4 * index, "u32", confidence="medium")
            offset += stride
            block += 1


def decode_display(table):
    table.layout(4, "supported_devices:u16 path_count:u8")
    records(table, 8, table.number(6, 1), "path",
            "display_object_id:u16 display_record_offset:u16 encoder_object_id:u16 "
            "external_encoder_object_id:u16 encoder_record_offset:u16 external_encoder_record_offset:u16 "
            "device_tag:u16 priority_id:u8 _:u8")
    paths = list(table.children)
    offsets = sorted({f["value"] for path in paths for name, f in path.fields.items()
                      if name.endswith("record_offset") and f["value"]})
    minimum = 8 + len(paths) * 16
    layouts = {
        1: "i2c_id:u8 i2c_slave_address:u8", 2: "pin_id:u8 plugin_pin_state:u8",
        3: "connector_caps:u16", 4: "connector_max_speed:u32:MHz",
        20: "encoder_caps:u32", 21: "bracket_length:u8:mm bracket_width:u8:mm connector_count:u8 _:u8",
        23: "display_connector_caps:u32",
    }
    for i, start in enumerate(offsets):
        stop = (offsets + [table.size])[i + 1]
        if not minimum <= start < stop <= table.size:
            raise RomError("display record pointer outside its record area")
        chain = table.sub(start, stop - start, f"record_chain[{start:#x}]")
        cursor = 0
        while cursor < chain.size:
            kind = chain.number(cursor, 1)
            if kind == 0xff:
                chain.field("end_marker", cursor, "u8")
                break
            size = chain.number(cursor + 1, 1)
            if size < 2:
                raise RomError("display record has invalid size")
            record = chain.sub(cursor, size, f"record[{cursor:#x}]")
            record.layout(0, "record_type:u8 record_size:u8")
            if kind in layouts:
                record.layout(2, layouts[kind])
            if kind == 9:
                record.layout(2, "flag:u8 pin_count:u8")
                records(record, 4, record.number(3, 1), "pin", "gpio_id:u8 gpio_pinstate:u8")
            if kind == 21:
                records(record, 6, record.number(4, 1), "connector",
                        "connector_object_id:u16 connector_type:u8 position:u8")
            cursor += size
        else:
            raise RomError("display record chain lacks a terminator")


def decode_gpio(table):
    if (table.size - 4) % 8:
        raise RomError("GPIO lookup table has a partial record")
    records(table, 4, (table.size - 4) // 8, "gpio",
            "data_a_reg_index:u32 gpio_bitshift:u8 gpio_mask_bitshift:u8 gpio_id:u8 _:u8")


def decode_voltage(table):
    cursor = 4
    index = 0
    while cursor < table.size:
        size = table.number(cursor + 2, 2)
        if size < 4:
            raise RomError(f"voltage object {index}: invalid size")
        obj = table.sub(cursor, size, f"voltage_object[{index}]")
        obj.layout(0, "voltage_type:u8 voltage_mode:u8 object_size:u16")
        mode = obj.number(1, 1)
        if mode == 3:
            obj.layout(4, "regulator_id:u8 i2c_id:u8 i2c_slave_address:u8 i2c_control_offset:u8 "
                          "i2c_flags:u8 i2c_speed:u8:kHz _:hex2")
        elif mode in (0, 4):
            obj.layout(4, "gpio_control_id:u8 entry_count:u8 phase_delay:u8:us _:u8 gpio_mask:u32")
            records(obj, 12, obj.number(5, 1), "gpio", "gpio_register_value:u32 voltage:u16:mV")
        elif mode == 7:
            obj.layout(4, "loadline_psi1_raw:u8 psi0_l_vid_threshold:u8 psi0_enable:u8 "
                          "maxvstep:u8 telemetry_offset:u8 telemetry_gain:u8")
        elif mode == 9:
            obj.field("merged_rail_type", 4, "u8")
        cursor += size
        index += 1


DECODERS = {
    (12, 2, 1): decode_gpio,
    (15, 8, 1): decode_powerplay,
    (22, 1, 4): decode_display,
    (28, 2, 3): decode_vram,
    (32, 4, 1): decode_voltage,
}


def atom_section(data, offset, size, name):
    limit = Region(data, 0, size, "legacy_span", SOURCES["atom"])
    extent = limit.number(offset, 2)
    if extent < 4:
        raise RomError(f"{name}: table is shorter than common header")
    limit.read(offset, extent)
    return Region(data, offset, extent, name, limit.source)


def parse_master(data, offset, legacy_size, kind):
    directory = atom_section(data, offset, legacy_size, f"atom_master_{kind}")
    rev = common(directory)
    if (directory.size - 4) % 2:
        raise RomError(f"{directory.name}: misaligned offset table")
    tables = []
    for index, pos in enumerate(range(4, directory.size, 2)):
        at = directory.field(f"table_pointer[{index}]", pos, "u16")
        if not at:
            continue
        names = COMMAND_NAMES if kind == "command" else DATA_NAMES
        name = names.get(index, f"table_{index:02x}") if rev == (2, 1) else f"table_{index:02x}"
        table = atom_section(data, at, legacy_size, name)
        table_rev = common(table)
        if kind == "command":
            table.field("function_attributes_raw", 4, "u16")
        elif rev == (2, 1):
            key = index, *table_rev
            if key in FIXED:
                fixed_table(table, index, table_rev)
            elif key in DECODERS:
                DECODERS[key](table)
        tables.append({"index": index, "revision": list(table_rev), **table.result()})
    return directory.result(), tables


def parse_psp(data, at):
    if not at:
        return None
    header = Region(data, at, 16, "psp_header", SOURCES["psp"])
    if header.read(0, 4) != b"$PSP":
        raise RomError(f"ATOM PSP pointer at {at:#x} lacks the expected directory signature")
    count = header.number(8, 4)
    if count > 256:
        raise RomError("PSP entry count exceeds supported limit")
    psp = Region(data, at, 16 + 16 * count, "psp_directory", SOURCES["psp"])
    psp.layout(0, "signature:ascii4 stored_checksum:u32 entry_count:u32 header_extra_raw:u32")
    payloads = []
    for index in range(count):
        entry = psp.sub(16 + 16 * index, 16, f"entry[{index}]")
        entry.layout(0, "type_and_flags_raw:u32 payload_size:u32 location_raw:u64")
        raw_location = entry.number(8, 8)
        extent = entry.number(4, 4)
        result = {"index": index, "entry_type": entry.number(0, 1), "location_status": "unknown"}
        if raw_location <= len(data) and extent <= len(data) - raw_location:
            payload = Region(data, raw_location, extent, f"psp_payload[{index}]", COVERAGE_SOURCE)
            result["location_status"] = "bounded_rom_relative_candidate"
            if extent >= 0x100 and payload.read(16, 4) == b"$PS1":
                for name, offset, kind in [("header_magic",16,"ascii4"), ("signed_size_raw",20,"u32"),
                                            ("encrypted_flag_raw",24,"u32"), ("signed_flag_raw",48,"u32"),
                                            ("compressed_flag_raw",72,"u32")]:
                    payload.field(name, offset, kind, source=SOURCES["ps1"], confidence="medium")
            result["payload"] = payload.result()
        payloads.append(result)
    # coreboot's published $PSP algorithm covers the count, additional info,
    # and complete entries following the stored checksum, as LE 16-bit words.
    low = high = 0
    for (word,) in iter_unpack("<H", psp.read(8, psp.size - 8)):
        low = (low + word) % 65535
        high = (high + low) % 65535
    checksum = (high << 16) | low
    return {"directory": psp.result(), "payloads": payloads,
            "checksum": {"offset": at + 8, "size": psp.size - 8, "data_type": "derived_fletcher32_le",
                         "value": checksum, "source_reference": SOURCES["psp_checksum"],
                         "confidence": "high", "valid": checksum == psp.number(4, 4)},
            "signature_verification": "unknown"}


def analyze_rom(data):
    if not 512 <= len(data) <= MAX_ROM_BYTES:
        raise RomError("ROM length must be between 512 bytes and 16 MiB")
    images = pci_images(data)
    report = {
        "schema_version": 2, "size": len(data), "sha256": sha256(data).hexdigest(),
        "pci_images": images, "sources": SOURCES, "atom": None, "psp": None,
    }
    end = images[-1]["offset"] + images[-1]["size"]
    if end < len(data):
        tail = Region(data, end, len(data)-end, "beyond_pci_chain", COVERAGE_SOURCE)
        report["beyond_pci_chain"] = tail.result()
    if images[0]["code_type"] != 0:
        return report
    legacy_size = images[0]["size"]
    legacy = Region(data, 0, legacy_size, "legacy", SOURCES["interpreter"])
    at = legacy.field("atom_header_pointer", 0x48, "u16")
    if not at or at + 8 > legacy.size or legacy.read(at + 4, 4) not in (b"ATOM", b"MOTA"):
        report["atom_detection"] = "no recognized ATOM header at pointer"
        return report
    header = atom_section(data, at, legacy_size, "atom_rom_header")
    rev = common(header)
    header.layout(4, "atom_signature:ascii4")
    report["atom"] = {"header_pointer": legacy.fields["atom_header_pointer"], "header": header.result()}
    if rev not in ((1, 1), (2, 1), (2, 2)):
        report["atom_detection"] = "unsupported ATOM ROM header revision"
        return report
    header.layout(8, "bios_segment_address:u16 protected_mode_offset:u16 config_filename_offset:u16 "
                     "crc_block_offset:u16 boot_message_offset:u16 int10_offset:u16 pci_bus_init_code:u16 "
                     "io_base_address:u16 subsystem_vendor_id:u16 subsystem_device_id:u16 pci_info_offset:u16 "
                     "master_command_offset:u16 master_data_offset:u16")
    if rev == (2, 2):
        report["psp"] = parse_psp(data, header.field("psp_directory_offset", 36, "u32"))
    atom = report["atom"]
    atom["header"] = header.result()
    strings = {}
    for name, pointer in [("config_filename", "config_filename_offset"), ("boot_message", "boot_message_offset")]:
        start = header.fields[pointer]["value"]
        if not 0 < start < legacy_size:
            continue
        bound = min(legacy_size, start + 256)
        stop = data.find(b"\0", start, bound)
        if stop > start:
            legacy.field(name, start, f"ascii{stop - start + 1}", source=SOURCES["atom"])
            strings[name] = legacy.fields[name]
    atom["identification_strings"] = strings
    for kind, header_field in [("command", "master_command_offset"), ("data", "master_data_offset")]:
        offset = header.fields[header_field]["value"]
        if offset:
            atom[f"{kind}_directory"], atom[f"{kind}_tables"] = parse_master(data, offset, legacy_size, kind)
    return report
