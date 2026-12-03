"""Regression tests for the supplied firmware and synthetic boundary cases."""

import csv
import tempfile
import unittest
from pathlib import Path

from firmware.parser import RomError, analyze_rom
from firmware.parser.__main__ import comparison, extraction_plan, identity
from firmware.patcher.__main__ import backup, dry_run, verify_reads
from rom_fixtures import MI25, REA_RESULTS, WX

@unittest.skipUnless(WX.is_file() and MI25.is_file(), "local Vega ROM references required")
class TestRom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wx = WX.read_bytes()
        cls.mi25 = MI25.read_bytes()
        cls.w = analyze_rom(cls.wx)
        cls.m = analyze_rom(cls.mi25)

    def test_wx_identity_and_integrity(self):
        self.assertEqual(self.w["sha256"], "2008f3ee301577348e030fe1d746b22a8a40cba35cc0439580aa64ea9de5837a")
        self.assertEqual(identity(self.w)["pci_images"], [
            {"vendor_id": 0x1002, "device_id": 0x6861, "code_type": 0},
            {"vendor_id": 0x1002, "device_id": 0x6861, "code_type": 3},
        ])
        self.assertEqual(identity(self.w)["subsystem_device_id"], 0x0c1e)
        self.assertTrue(self.w["pci_images"][0]["checksum"]["valid"])
        self.assertTrue(self.w["psp"]["checksum"]["valid"])

    def test_mi25_identity_and_integrity(self):
        self.assertEqual(self.m["sha256"], "9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26")
        self.assertEqual(identity(self.m)["pci_images"], [{"vendor_id": 0x1002, "device_id": 0x6860, "code_type": 0}])
        self.assertEqual(identity(self.m)["subsystem_device_id"], 0x0c35)
        self.assertTrue(self.m["pci_images"][0]["checksum"]["valid"])
        self.assertTrue(self.m["psp"]["checksum"]["valid"])

    def test_atom_inventory_matches_rea(self):
        saved = REA_RESULTS / "atombios/tables.tsv"
        with saved.open() as file:
            rows = list(csv.DictReader(file, delimiter="\t"))
        for kind in ("command", "data"):
            original = {(int(row["index"], 16), int(row["rom_offset"], 16), int(row["length"]))
                        for row in rows if row["kind"] == kind}
            current = {(t["index"], t["offset"], t["size"]) for t in self.w["atom"][f"{kind}_tables"]}
            self.assertEqual(current, original)

    def test_board_differences(self):
        values = []
        for r in (self.w, self.m):
            tables = {x["index"]: x for x in r["atom"]["data_tables"]}
            pp = {x["name"]: x for x in tables[15]["children"]}
            vram = {x["name"]: x["sha256"] for x in tables[28]["children"]}
            values.append((pp["power_tune"]["fields"]["socket_power_limit"]["value"],
                           tables[22]["fields"]["path_count"]["value"],
                           vram))
        self.assertEqual([x[:2] for x in values], [(170, 9), (110, 0)])
        for region in ("module[0]", "mem_adjust", "mem_clk_patch"):
            self.assertEqual(values[0][2][region], values[1][2][region])
        self.assertNotEqual(values[0][2]["mc_phyinit"], values[1][2]["mc_phyinit"])

    def test_gfxclk_revision_1_uses_v2_record_stride(self):
        clocks = []
        for report in (self.w, self.m):
            pp = next(t for t in report["atom"]["data_tables"] if t["index"] == 15)
            gfx = next(t for t in pp["children"] if t["name"] == "gfxclk")
            self.assertEqual(gfx["fields"]["revision"]["value"], 1)
            addresses = [row["fields"]["clock"]["offset"] for row in gfx["children"]]
            self.assertEqual([b-a for a, b in zip(addresses, addresses[1:])], [13] * 7)
            clocks.append([row["fields"]["clock"]["value"] for row in gfx["children"]])
        self.assertEqual(clocks[0], [85200, 99100, 113800, 126900, 134800, 139900, 144000, 150000])
        self.assertEqual(clocks[1][0], 30000)

    def test_every_field_reconciles_to_wire_value(self):
        def walk(value):
            if isinstance(value, dict):
                if {"offset", "size", "data_type", "value", "source_reference", "confidence"} <= value.keys():
                    yield value
                for child in value.values():
                    yield from walk(child)
            elif isinstance(value, list):
                for child in value:
                    yield from walk(child)
        for raw, report in ((self.wx, self.w), (self.mi25, self.m)):
            for field in walk(report):
                start, size, kind, observed = (field[k] for k in ("offset", "size", "data_type", "value"))
                self.assertTrue(0 <= start <= start + size <= len(raw))
                data = raw[start:start+size]
                if kind in {"u8", "u16", "u32", "u64"}:
                    self.assertEqual(int.from_bytes(data, "little"), observed)
                elif kind.startswith("hex"):
                    self.assertEqual(data.hex(), observed)
                elif kind == "unknown_bytes":
                    self.assertIsNone(observed)
                self.assertTrue(field["source_reference"])

    def test_comparison_partitions_and_reports_relocations(self):
        result = comparison(self.wx, self.w, self.mi25, self.m)
        position = 0
        for run in result["by_file_offset"]:
            self.assertEqual(run["offset"], position)
            position += run["size"]
        self.assertEqual(position, len(self.mi25))
        sections = {r["name"]: r for r in result["sections"]}
        self.assertEqual(sections["atom.data.18.umc_info"]["status"], "identical_relocated")
        self.assertEqual(sections["atom.data.1c.vram_info"]["changed_relative_ranges"],
                         [{"offset": 0x30d, "size": 1, "status": "modified",
                           "left_hex": "b6", "right_hex": "36"}])

    def test_extraction_uses_exact_declared_spans(self):
        extracted = extraction_plan(self.wx, self.w, False)
        self.assertEqual(extracted["pci-0.rom"], self.wx[:0xee00])
        detail = self.w["pci_images"][1]["efi_payload"]
        self.assertEqual(extracted["pci-1-uefi.payload"], self.wx[0xee50:0xee50+detail["size"]])
        self.assertEqual(extracted["psp-10-type-23.bin"], self.wx[0x22000:0x27000])

    def test_malformed_pci_and_atom_rejected(self):
        for offset, replacement in ((0, b"\0\0"), (24, b"\xff\xff"), (0x2b8, b"\0\0"),
                                    (0x29e, b"\xff\xff")):
            broken = self.wx[:offset] + replacement + self.wx[offset+len(replacement):]
            with self.subTest(offset=offset), self.assertRaises(RomError):
                analyze_rom(broken)
        with self.assertRaises(RomError):
            analyze_rom(self.wx[:0xee10])

    def test_checksum_mutations_are_reported(self):
        broken = bytearray(self.wx)
        broken[0x100] ^= 1
        self.assertFalse(analyze_rom(broken)["pci_images"][0]["checksum"]["valid"])
        broken[0x9b9c] ^= 1
        self.assertFalse(analyze_rom(broken)["psp"]["checksum"]["valid"])

    def test_backup_rejects_same_file_and_wrong_board(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / f"read{i}.rom" for i in range(3)]
            with self.assertRaisesRegex(RomError, "separately"):
                verify_reads([MI25] * 3)
            for path in paths:
                path.write_bytes(self.wx)
            with self.assertRaisesRegex(RomError, "identity"):
                verify_reads(paths)
            for path in paths:
                path.write_bytes(self.mi25)
            paths[1].write_bytes(self.mi25[:-1] + bytes([self.mi25[-1] ^ 1]))
            with self.assertRaisesRegex(RomError, "differ"):
                verify_reads(paths)

    def test_backup_manifest_and_refusal_to_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            paths = [base / f"read{i}.rom" for i in range(3)]
            for path in paths:
                path.write_bytes(self.mi25)
            target = base / "board-a"
            try:
                result = backup(paths, "test-board", target)
                self.assertEqual(result["sha256"], self.m["sha256"])
                self.assertEqual((target / "original.rom").read_bytes(), self.mi25)
                self.assertEqual((target / "original.rom").stat().st_mode & 0o222, 0)
                with self.assertRaises(FileExistsError):
                    backup(paths, "test-board", target)
            finally:
                if target.exists():
                    target.chmod(0o755)

    def test_dry_run_refuses_unapproved_revisions(self):
        with self.assertRaisesRegex(RomError, "unapproved"):
            dry_run(self.mi25, self.m, [], None)


class TestSyntheticRom(unittest.TestCase):
    def test_dry_run_reverse_and_checksum_on_synthetic_rom(self):
        raw = bytearray(512)
        raw[0:3] = b"\x55\xaa\x01"
        raw[24:26] = b"\x20\0"
        raw[32:40] = b"PCIR\x02\x10\x60\x68"
        raw[42] = 24
        raw[48] = 1
        raw[53] = 0x80
        raw[-1] = (-sum(raw)) % 256
        report = analyze_rom(raw)
        changes = [{"offset": 400, "before": 0, "after": 7}]
        policy = {"allowed_ranges": [(400, 401)], "checksum_offset": 511}
        manifest = dry_run(raw, report, changes, policy)
        self.assertEqual(raw[400], 0)
        self.assertEqual({c["offset"] for c in manifest["changes"]}, {400, 511})
        modified = raw.copy()
        for change in manifest["changes"]:
            modified[change["offset"]] = change["after"]
        self.assertEqual(sum(modified) % 256, 0)
        for change in manifest["reverse"]:
            modified[change["offset"]] = change["after"]
        self.assertEqual(modified, raw)
        with self.assertRaisesRegex(RomError, "disallowed"):
            dry_run(raw, report, [{"offset": 401, "before": 0, "after": 7}], policy)
