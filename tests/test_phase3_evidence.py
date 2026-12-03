"""Firmware evidence and hardware runner tests with clean-clone inputs."""

import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
import struct
import tempfile
import threading
import sys
import unittest
from unittest.mock import patch

from firmware.branches.composition import compose
from firmware.gop_validate import inspect_pe
from firmware.knowledge import build
from firmware.parser import RomError
from firmware.patcher.__main__ import verify_reads
from validation.hardware import ControlError, ensure_attestation, load_state, queue, resource_ranges
from dashboard.__main__ import Handler, Simulation
from control.workloads import JobQueue, Workload

ROOT = Path(__file__).resolve().parents[1]
GOP_GUID = bytes.fromhex("dea94290dc23384a96fb7aded080516a")


def fixture_pe():
    raw = bytearray(1024)
    raw[:2] = b"MZ"
    struct.pack_into("<I", raw, 0x3C, 64)
    raw[64:68] = b"PE\x00\x00"
    struct.pack_into("<HH", raw, 68, 0x8664, 1)
    struct.pack_into("<H", raw, 84, 112)
    optional = 88
    struct.pack_into("<H", raw, optional, 0x20B)
    struct.pack_into("<I", raw, optional + 16, 4096)
    struct.pack_into("<II", raw, optional + 32, 4096, 512)
    struct.pack_into("<II", raw, optional + 56, 8192, 512)
    struct.pack_into("<H", raw, optional + 68, 11)
    struct.pack_into("<8sIIII", raw, 200, b".text", 512, 4096, 512, 512)
    struct.pack_into("<I", raw, 236, 0x20000000)
    raw[512:528] = GOP_GUID
    return raw


class TestFirmwareEvidence(unittest.TestCase):
    def test_graph_reproduces_report_and_preserves_uncertainty(self):
        graph = build()
        path = ROOT / "firmware/analysis/phase3/firmware-graph.json"
        self.assertEqual(json.dumps(graph, indent=2) + "\n", path.read_text())
        self.assertEqual(len(graph["nodes"]), 553)
        self.assertTrue(any(row["kind"] == "rea_resolved_call" and row["from"] == "uefi:0x22ac"
                            for row in graph["edges"]))
        node = next(node for node in graph["nodes"] if node["id"] == "uefi:0x22ac")
        self.assertEqual(node["confidence"], "inferred_semantics")
        self.assertTrue(node["unknown_behavior"])

    def test_gop_binding_distinguishes_family_lookup_from_display_gate(self):
        graph = build()
        binding = graph["gop_followup"]["driver_binding"]
        self.assertEqual(binding["callbacks"], {"supported": "0x15c4", "start": "0x1828", "stop": "0x1e24"})
        self.assertEqual(binding["rom_display_field_gate"]["min_content_revision"], 4)
        references = binding["rom_reference_inputs"]
        self.assertEqual(references["wx9100"]["pci_known_family"], [16, 1])
        self.assertEqual(references["mi25-community"]["pci_known_family"], [16, 1])
        self.assertFalse(references["wx9100"]["display_support_gate_blocks"])
        self.assertTrue(references["mi25-community"]["display_support_gate_blocks"])
        self.assertEqual(binding["alternate_rom_pointer"]["runtime_status"], "unverified")

    def test_gop_edid_transport_matches_two_independent_table_digests(self):
        graph = build()
        transport = graph["gop_followup"]["edid_transport"]
        self.assertEqual(transport["cached_base_block_bytes"], 128)
        self.assertEqual(transport["initialization_refresh"]["mode"], 1)
        self.assertFalse(transport["mode_zero_refreshes"])
        self.assertEqual(
            [(bus["slot_index"], bus["dword_operand_base"]) for bus in transport["buses"]],
            [(0x36, 0x4a64), (0x4e, 0x4c26)],
        )
        self.assertTrue(all(bus["reference_cmd_payloads_identical"] for bus in transport["buses"]))
        nodes = {node["id"]: node for node in graph["nodes"]}
        for bus in transport["buses"]:
            wx, mi = bus["reference_cmd_rom_offsets"]
            wx_digest = nodes[f"wx-atom:{wx}"]["payload_sha256"]
            self.assertEqual(len(wx_digest), 64)
            self.assertEqual(wx_digest, nodes[f"mi25-atom:{mi}"]["payload_sha256"])

    def test_pe_validates_executable_entry_and_section_bounds(self):
        raw = fixture_pe()
        report = inspect_pe(bytes(raw))
        self.assertEqual(report["guid_references"][0]["offset"], 512)
        self.assertEqual(report["certificate_trust"], "NOT_VERIFIED")
        self.assertEqual(report["checksum"]["status"], "ABSENT")
        struct.pack_into("<I", raw, 152, report["checksum"]["computed"])
        self.assertEqual(inspect_pe(bytes(raw))["checksum"]["status"], "PASS")
        self.assertEqual(inspect_pe(bytes(raw[:-1]) + b"\x01")["checksum"]["status"], "FAIL")
        with self.assertRaises(RomError):
            inspect_pe(bytes(raw[:-1]))
        struct.pack_into("<I", raw, 104, 8192)
        with self.assertRaisesRegex(RomError, "entry point"):
            inspect_pe(bytes(raw))

    def test_hybrid_planner_records_dependencies_without_emitting_rom(self):
        root = ROOT / "firmware/analysis/phase2"
        mi = json.loads((root / "mi25-community.json").read_text())
        wx = json.loads((root / "wx9100.json").read_text())
        result = compose("hybrid", "D05133", mi,
                         {"powerplay": "mi", "core_clock": "wx", "gop": "wx"}, {"mi": mi, "wx": wx})
        self.assertLess(result["module_order"].index("powerplay"), result["module_order"].index("core_clock"))
        self.assertEqual(result["construction_status"], "BLOCKED")
        self.assertFalse(result["flashable"])
        self.assertTrue(any("mixed donor" in row["reason"] for row in result["blockers"]))
        self.assertTrue(any("vendor/device" in row["reason"] for row in result["blockers"]))


class TestHardwareRunner(unittest.TestCase):
    def test_dependency_and_bar_checks(self):
        states = {row["id"]: row for row in queue({"VR-H01": {}})}
        self.assertEqual(states["VR-H02"]["status"], "NOT_RUN")
        self.assertEqual(states["VR-H05"]["missing"], ["VR-H02", "VR-H03", "VR-H04"])
        ranges = resource_ranges("0x10000000 0x1fffffff 0x2200\n0x0 0x0 0x0")
        self.assertEqual([r["bytes"] for r in ranges], [256 * 1024**2, 0])
        self.assertEqual(resource_ranges("100 99 200"), [])

    def test_invalid_attestations_and_report_symlink_are_rejected(self):
        with self.assertRaises(ControlError):
            ensure_attestation("VERIFIED")
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            self.assertEqual(load_state(report)["completed"], {})
            report.symlink_to(Path(directory) / "elsewhere")
            with self.assertRaises(OSError):
                load_state(report)

    def test_hardware_reports_are_evidence_only(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            report.write_text('{"schema_version": 1, "completed": {"VR-H03": {"status": "VERIFIED"}}, "attempts": []}')
            with self.assertRaisesRegex(ValueError, "invalid validation"):
                load_state(report)

    def test_flash_reads_refuse_aliases_without_opening_special_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / "original.rom"
            original.write_bytes(b"synthetic")
            alias = root / "alias.rom"
            alias.hardlink_to(original)
            with self.assertRaisesRegex(RomError, "separately"):
                verify_reads([original, alias, original])
            alias.unlink()
            alias.symlink_to(original)
            with self.assertRaises(OSError):
                verify_reads([original, alias, original])
            alias.unlink()
            import os
            os.mkfifo(alias)
            with self.assertRaisesRegex(RomError, "separately"):
                verify_reads([original, alias, original])


class TestSimulationAPI(unittest.TestCase):
    def test_origin_token_input_and_hardware_write_routes(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            token = "f" * 64
            server.simulation = Simulation(token.encode())
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                same = f"http://127.0.0.1:{server.server_port}"
                headers = {"Origin": same, "Authorization": f"Bearer {token}", "Content-Type": "application/json"}
                path = "/api/simulation/trial"
                body = '{"workload":"compute"}'
                for url, data, meta, expected in (
                    (path, body, {**headers, "Origin": "http://elsewhere.invalid"}, 403),
                    (path, body, {**headers, "Authorization": "Bearer wrong"}, 401),
                    (path, '{"workload":"compute","command":"anything"}', headers, 400),
                    ("/api/flash", body, headers, 404),
                    (path, body, headers, 200),
                ):
                    with self.subTest(expected=expected):
                        conn = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
                        try:
                            conn.request("POST", url, data, meta)
                            response = conn.getresponse()
                            self.assertEqual(response.status, expected)
                            if expected == 200:
                                self.assertEqual(json.loads(response.read())["hardware"], "synthetic")
                        finally:
                            conn.close()
                self.assertEqual(len(server.simulation.state()["recent_trials"]), 1)
            finally:
                server.shutdown()
                worker.join()


class TestJobQueue(unittest.TestCase):
    def test_registered_execution_timeout_cancellation_and_records(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = {
                "success": Workload((sys.executable, "-c", "print('cpu result')"), 10),
                "timeout": Workload((sys.executable, "-c", "import time; time.sleep(10)"), 0.2),
                "gpu": Workload((sys.executable,), 10, "gpu"),
            }
            output = Path(directory) / "run"
            with patch("control.workloads.os.getuid", return_value=1000), patch(
                    "control.workloads.os.geteuid", return_value=1000):
                jobs = JobQueue(output, registry)
            with self.assertRaisesRegex(ValueError, "no registered CPU"):
                jobs.submit("gpu")
            jobs.submit("success")
            jobs.submit("timeout")
            jobs.submit("success")
            rows = jobs.run(lambda: jobs.jobs["2"]["status"] == "TIMEOUT")
            self.assertEqual([row["status"] for row in rows], ["PASS", "TIMEOUT", "CANCELED"])
            self.assertEqual((output / rows[0]["log"]).read_text(), "cpu result\n")
            self.assertEqual(json.loads((output / "jobs.json").read_text())["jobs"], rows)
