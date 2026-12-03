"""Bounded read-only reconstruction of MI25 ATOM SMC DPM 3.1."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from firmware.parser import RomError
from firmware.parser.__main__ import read_rom
from firmware.parser.layouts import LINUX

ABI = LINUX + "pm/powerplay/inc/smu9_driver_if.h"
HWMGR = LINUX + "pm/powerplay/hwmgr/vega10_hwmgr.c"
TRANSFER = LINUX + "pm/powerplay/smumgr/vega10_smumgr.c"
ATOM = LINUX + "include/atomfirmware.h"
SIZE = 800  # sizeof(PPTable_t) from the pinned Linux header
WATERMARK_SIZE = 124  # sizeof(Watermarks_t)
TYPES = {"u8": 1, "u16": 2, "u32": 4, "i16": 2, "i32": 4}

PLL = "fb_mult:u32 ss_fb_mult:u32 ss_slew_frac:u16 ss_on:u8 did:u8"
CURVE = "m1:i32 m2:i32 b:i32 m1_shift:u8 m2_shift:u8 b_shift:u8 _:u8"
VDROOP = "a0:i32 a1:i32 a2:i32 a0_shift:u8 a1_shift:u8 a2_shift:u8 _:u8"
CLOCKS = ("dcefclk", "dispclk", "pixclk", "phyclk")
# Offset anchors are independently checked against compiled offsetof().
BLOCKS = {
    0x000: "socket_power_limit:u16:W tdc_limit:u16:A edc_limit:u16:A edge_limit:u16:C "
           "hotspot_limit:u16:C hbm_limit:u16:C vr_soc_limit:u16:C vr_mem_limit:u16:C "
           "liquid1_limit:u16:C liquid2_limit:u16:C plx_limit:u16:C load_line_resistance:u16:mOhm "
           "fit_limit:u32 liquid1_i2c_address:u8 liquid2_i2c_address:u8 vr_i2c_address:u8 plx_i2c_address:u8 "
           "gemini_mode:u8 _:u8 _:u16 gemini_aperture_high:u32 gemini_aperture_low:u32 "
           "liquid_i2c_scl:u8 liquid_i2c_sda:u8 vr_i2c_scl:u8 vr_i2c_sda:u8 "
           "plx_i2c_scl:u8 plx_i2c_sda:u8 _:u16 ulv_offset_vid:u8:SVI2_VID "
           "ulv_smnclk_did:u8 ulv_mp1clk_did:u8 ulv_gfxclk_bypass:u8",
    0x040: "min_voltage_vid:u8:SVI2_VID max_voltage_vid:u8:SVI2_VID max_vid_step:u8 _:u8 "
           "ulv_phase_shedding_psi0:u8 ulv_phase_shedding_psi1:u8 _:u16",
    0x1B0: "gfx_dpm_voltage_mode:u8 soc_dpm_voltage_mode:u8 uclk_dpm_voltage_mode:u8 "
           "uvd_dpm_voltage_mode:u8 vce_dpm_voltage_mode:u8 mp0_dpm_voltage_mode:u8 "
           "display_dpm_voltage_mode:u8 _:u8 gfxclk_slew_rate:u16 _:u16 "
           "low_gfxclk_interrupt_threshold:u32 gfxclk_average_alpha:u8 "
           "socclk_average_alpha:u8 uclk_average_alpha:u8 gfx_activity_average_alpha:u8",
    0x1FC: "lowest_uclk_reserved_for_ulv:u8 _:u8 _:u16 num_memory_channels:u16 memory_channel_width:u16:bits",
    0x220: "fan_stop_temp:u16:C fan_start_temp:u16:C fan_gain_edge:u16 fan_gain_hotspot:u16 "
           "fan_gain_liquid:u16 fan_gain_vr_vddc:u16 fan_gain_vr_mvdd:u16 fan_gain_plx:u16 fan_gain_hbm:u16 "
           "fan_pwm_min:u16 fan_acoustic_limit:u16:RPM fan_throttling:u16:RPM fan_maximum:u16:RPM "
           "fan_target_temp:u16:C fan_target_gfxclk:u16 fan_zero_rpm_enable:u8 _:u8 "
           "fuzzy_fan_error_delta:i16 fuzzy_fan_error_rate_delta:i16 fuzzy_fan_pwm_delta:i16 _:u16 "
           "ac_dc_gpio:u8 ac_dc_polarity:u8 vr0_hot_gpio:u8 vr0_hot_polarity:u8 "
           "vr1_hot_gpio:u8 vr1_hot_polarity:u8 _:u16 led_pin0:u8 led_pin1:u8 led_pin2:u8 _:u8 "
           "override_btc_gb_cks_on:u8 override_avfs_gb_cks_on:u8 _:u16",
    0x2AC: "dc_tol_sigma:u16 platform_mean:u16 platform_sigma:u16 psm_age_compfactor:u16 "
           "dpm_level_power_delta:u32 enable_boost_state:u8 aconstant_shift:u8 dc_tol_sigma_shift:u8 "
           "psm_age_compfactor_shift:u8 boost_start_temp:u16:C boost_stop_temp:u16:C",
}


class FieldReader:
    def __init__(self, raw, start, size, owner, source):
        if start < 0 or size < 0 or start + size > len(raw):
            raise RomError(f"{owner}: outside source ROM")
        self.raw, self.start, self.size, self.owner, self.source = raw, start, size, owner, source
        self.fields = []
        self.covered = set()

    def read(self, name, index, kind, unit=None):
        size = TYPES[kind]
        if index < 0 or index + size > self.size:
            raise RomError(f"{self.owner}/{name}: outside table")
        if name == "_":
            return
        span = set(range(index, index + size))
        if span & self.covered:
            raise RomError(f"{self.owner}/{name}: schema overlaps")
        self.covered |= span
        at = self.start + index
        wire = self.raw[at:at + size]
        signed = kind.startswith("i")
        value = int.from_bytes(wire, "little", signed=signed)
        magnitude = 2 ** (size * 8 - signed)
        self.fields.append({"field": name, "offset": at, "table_offset": index, "length": size,
                            "type": kind, "endianness": "little", "units": unit,
                            "raw_hex": wire.hex(), "value": value, "original_value": value,
                            "proposed_value": None,
                            "legal_encoding_range": [-magnitude if signed else 0, magnitude - 1],
                            "evidence": self.source, "structure": self.owner,
                            "confidence": "ABI_CORRELATED", "validation_status": "EXPERIMENTAL"})

    def layout(self, at, spec, prefix=""):
        for token in spec.split():
            name, kind, *unit = token.split(":")
            self.read(name if name == "_" else prefix + name, at, kind, *unit)
            at += TYPES[kind]
        return at

    def sequence(self, at, count, name, spec):
        for index in range(count):
            at = self.layout(at, spec, f"{name}[{index}]/")

    def result(self):
        return {"offset": self.start, "length": self.size, "structure": self.owner,
                "sha256": sha256(self.raw[self.start:self.start+self.size]).hexdigest(),
                "fields": self.fields, "uninterpreted_ranges": [
                    {"offset": self.start + i, "length": j - i}
                    for i, j in self._gaps()]}

    def _gaps(self):
        i = 0
        while i < self.size:
            if i in self.covered:
                i += 1
                continue
            start = i
            while i < self.size and i not in self.covered:
                i += 1
            yield start, i


def pp_layout(reader):
    for offset, spec in BLOCKS.items():
        reader.layout(offset, spec)
    reader.sequence(0x038, 8, "soc_vid", "value:u8:SVI2_VID")
    reader.sequence(0x048, 8, "gfxclk_level", PLL)
    for index, name in enumerate(("socclk_did", "soc_dpm_voltage_index", "vclk_did", "dclk_did",
                                  "uvd_dpm_voltage_index", "eclk_did", "vce_dpm_voltage_index",
                                  "mp0clk_did", "mp0_dpm_voltage_index")):
        reader.sequence(0x0A8 + 8 * index, 8, name, "value:u8")
    for index, name in enumerate(CLOCKS):
        reader.sequence(0x0F0 + 32 * index, 8, f"display_clock/{name}", "frequency:u16:MHz vid:u16:SVI2_VID")
        reader.layout(0x170 + 16 * index, CURVE, f"display_to_gfxclk/{name}/")
    for offset, count, name, spec in [
        (0x1C4, 4, "mem_vid", "value:u8:VID"),
        (0x1C8, 4, "uclk_level", PLL),
        (0x1F8, 4, "mem_soc_voltage_index", "value:u8"),
        (0x204, 8, "cks_enable", "value:u8"),
        (0x20C, 8, "cks_vid_offset", "value:u8"),
        (0x214, 4, "psp_level_map", "value:u8"),
        (0x218, 2, "pcie_gen_speed", "value:u8"),
        (0x21A, 2, "pcie_lane_count_encoding", "value:u8"),
        (0x21C, 2, "lclk_did", "value:u8"),
        (0x298, 8, "static_voltage_offset_vid", "value:u8"),
        (0x2A0, 3, "ageing_constant", "value:u32"),
        (0x2CC, 8, "acg_enable", "value:u8"),
        (0x2F4, 8, "acg_frequency", "value:u32:MHz"),
    ]:
        reader.sequence(offset, count, name, spec)
    for offset, name, spec in [
        (0x258, "btc_gb_vdroop_cks_on", VDROOP), (0x268, "btc_gb_vdroop_cks_off", VDROOP),
        (0x278, "avfs_gb_cks_on", CURVE), (0x288, "avfs_gb_cks_off", CURVE),
        (0x2C0, "gfx_boost_state", PLL), (0x2D4, "acg_btc_gb_vdroop", VDROOP),
        (0x2E4, "acg_avfs_gb", CURVE),
    ]:
        reader.layout(offset, spec, name + "/")


def smc_dpm(raw, rom):
    if sha256(raw).hexdigest() != rom.get("sha256"):
        raise RomError("ROM report digest differs from input")
    atom = rom.get("atom") or {}
    table = next((t for t in atom.get("data_tables", []) if t["index"] == 2 and t["name"] == "smc_dpm_info"), None)
    if not table:
        return {"status": "ABSENT", "source_sha256": rom["sha256"]}
    start, size = table["offset"], table["size"]
    if table["revision"] != [3, 1]:
        return {"status": "UNSUPPORTED_REVISION", "revision": table["revision"], "source_sha256": rom["sha256"]}
    if size < 8 or start < 0 or start + size > len(raw):
        raise RomError("truncated ATOM SMC DPM 3.1 wrapper")
    if int.from_bytes(raw[start:start+2], "little") != size or raw[start+2:start+4] != b"\x03\x01":
        raise RomError("ATOM SMC DPM wrapper disagrees with the parsed table")
    pp_at = int.from_bytes(raw[start+4:start+6], "little")
    wm_at = int.from_bytes(raw[start+6:start+8], "little")
    if not 8 <= pp_at <= wm_at - SIZE or wm_at + WATERMARK_SIZE > size:
        raise RomError("ATOM SMC DPM ABI candidate offsets out of bounds or overlapping")
    if (pp_at, wm_at, size) != (0x24, 0x344, 0x3C0):
        return {"status": "UNSUPPORTED_LAYOUT", "revision": [3, 1], "source_sha256": rom["sha256"],
                "observed_header_words": [pp_at, wm_at], "size": size}
    pp = FieldReader(raw, start + pp_at, SIZE, "SMU9 PPTable_t candidate", ABI)
    pp_layout(pp)
    wm = FieldReader(raw, start + wm_at, WATERMARK_SIZE, "SMU9 Watermarks_t candidate", ABI)
    for at, name in [(0, "socclk"), (48, "dcefclk")]:
        wm.sequence(at, 4, name, "min_clock:u16:MHz max_clock:u16:MHz min_uclk:u16 max_uclk:u16 wm_setting:u8 _:u8 _:u16")
    return {"schema_version": 1, "status": "ABI_CORRELATED", "revision": [3, 1], "source_sha256": rom["sha256"],
            "table": {"master_index": 2, "offset": start, "length": size,
                      "sha256": sha256(raw[start:start+size]).hexdigest(), "source_reference": ATOM},
            "wrapper": {"candidate_relative_offsets": {"pp_table": pp_at, "watermarks": wm_at},
                        "offset_word_locations": [start + 4, start + 6],
                        "uninterpreted_ranges": [{"offset": start + 8, "length": pp_at - 8}]},
            "powerplay": pp.result(), "watermarks": wm.result(),
            "driver_evidence": {"legacy_vega10_source": HWMGR, "transfer_source": TRANSFER,
                                "scope": "Driver constructs host PPTable_t and transfers it to SMC. "
                                         "Consumption of the ROM-resident candidate is unverified."},
            "hardware_admission": "UNKNOWN", "editable": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    try:
        raw, report = read_rom(args.rom)
        result = smc_dpm(raw, report)
    except (OSError, RomError) as exc:
        parser.exit(2, f"SMC DPM error: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
