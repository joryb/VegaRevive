"""Phase 2 tests. All synthetic devices and performance evidence stay in temp files."""

from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from control import trial
from control.autotune import power_ladder, rank_trials
from control.cooling import advisory
from control.profiles import reviewed_profile
from control.reservations import release, reserve
from control.schedule import assign
from control.stability import assess
from control.sysfs import ControlError, device_at, dpm_levels, od_ranges
from dashboard.__main__ import Handler
from firmware.branches.__main__ import plan
from firmware.gop import references
from firmware.parser import RomError, analyze_rom
from firmware.patcher.__main__ import dry_run
from firmware.powerplay import edit_plan
from rom_fixtures import EFI, WX

BDF = "0000:03:00.0"
FINGERPRINT = "1" * 64


@contextmanager
def fixture():
    with tempfile.TemporaryDirectory() as location:
        root = Path(location)
        dev = root / BDF
        monitor = dev / "hwmon/hwmon4"
        monitor.mkdir(parents=True)
        (dev / "driver").symlink_to("/synthetic/drivers/amdgpu")
        fields = {"vendor": "0x1002", "device": "0x6860", "unique_id": "012345",
                  "class": "0x030000", "vbios_version": "fixture"}
        for key, value in fields.items():
            (dev / key).write_text(value)
        for key, value in {"name": "amdgpu", "power1_cap": "110000000", "power1_cap_min": "50000000",
                           "power1_cap_max": "120000000", "power1_input": "85000000",
                           "temp1_input": "45000"}.items():
            (monitor / key).write_text(value)
        gpu = device_at(root, BDF)
        envelope = {"fingerprint": gpu.fingerprint(), "bdf": BDF, "validation_status": "VERIFIED",
                    "evidence": "synthetic", "min_cap_uW": 80000000, "max_cap_uW": 110000000,
                    "max_temps_mC": {"temp1_input": 75000}}
        yield gpu, root / "state", envelope


def fake_workload(index, bdf, seconds, observe):
    observe()
    return {"status": "PASS", "architecture": "gfx900", "bdf": bdf}


class TestRuntime(unittest.TestCase):
    def test_telemetry_and_overdrive_ranges(self):
        with fixture() as (gpu, _, _):
            (gpu.path / "pp_od_clk_voltage").write_text("OD_SCLK:\n0: 500MHz 800mV\nOD_RANGE:\nSCLK: 500MHz 1500MHz\nVDDC: 800mV 1200mV\n")
            result = gpu.snapshot()
            self.assertEqual(result["od_ranges"]["SCLK"]["maximum"], 1500)
            self.assertEqual(result["hwmon"]["hwmon4"]["temp1_input"], "45000")
            self.assertIsNone(result["telemetry"]["mem_busy_percent"])
        self.assertEqual(od_ranges("OD_RANGE:\nSCLK: 1600MHz 1000MHz"), {})
        self.assertEqual(dpm_levels("S: 19Mhz *\n0: 615Mhz\n1: 800Mhz")[0],
                         {"level": "sleep", "clock_MHz": 19, "reported_active": True})

    def test_success_rollback_and_history(self):
        with fixture() as (gpu, state, policy):
            result = trial.run(gpu, state, policy, 90000000, 0, 10, fake_workload)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(gpu.cap(), 110000000)
            self.assertTrue(result["restored"])
            self.assertFalse((state / "pending.json").exists())
            self.assertEqual(len(list(state.glob("trial-*.json"))), 1)

    def test_identity_policy_and_raise_are_rejected(self):
        with fixture() as (gpu, state, policy):
            with self.assertRaisesRegex(ControlError, "reduce"):
                trial.run(gpu, state, policy, 115000000, 0, 10, fake_workload)
            with self.assertRaisesRegex(ControlError, "fingerprint"):
                trial.run(gpu, state, {**policy, "fingerprint": "unknown"}, 90000000, 0, 10, fake_workload)
            self.assertEqual(gpu.cap(), 110000000)

    def test_overheat_rolls_back(self):
        with fixture() as (gpu, state, policy):
            def heat(index, bdf, seconds, observe):
                (gpu.monitor() / "temp1_input").write_text("80000")
                observe()
            result = trial.run(gpu, state, policy, 90000000, 0, 10, heat)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(result["restored"])
            self.assertIn("thermal sensor", result["error"])

    def test_ignored_cap_write_fails_review(self):
        with fixture() as (gpu, state, policy), patch.object(gpu, "write_cap"):
            result = trial.run(gpu, state, policy, 90000000, 0, 10, fake_workload)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(result["restored"])
            self.assertIn("changed", result["error"])

    def test_device_rebind_keeps_recovery_journal(self):
        with fixture() as (gpu, state, policy):
            serial = gpu.path / "unique_id"
            def replace(index, bdf, seconds, observe):
                serial.write_text("abcd")
                observe()
            result = trial.run(gpu, state, policy, 90000000, 0, 10, replace)
            self.assertEqual(result["status"], "FAIL")
            self.assertFalse(result["restored"])
            self.assertTrue((state / "pending.json").exists())
            with self.assertRaisesRegex(ControlError, "identity changed"):
                trial.recover(gpu, state)
            serial.write_text("012345")
            self.assertEqual(trial.recover(gpu, state)["restored_uW"], 110000000)

    def test_pending_trial_is_never_overwritten(self):
        with fixture() as (gpu, state, policy):
            with trial.lock(state):
                trial.record(state, "pending.json", {"existing": True})
            with self.assertRaisesRegex(ControlError, "outstanding"):
                trial.run(gpu, state, policy, 90000000, 0, 10, fake_workload)
            self.assertEqual(json.loads((state / "pending.json").read_text()), {"existing": True})


class TestAnalysis(unittest.TestCase):
    @unittest.skipUnless(EFI.is_file(), "local WX9100 EFI extraction required")
    def test_gop_guid_uses_extracted_file_coordinates(self):
        raw = EFI.read_bytes()
        result = references(raw)
        self.assertEqual(result["offset_domain"], "extracted_efi_file")
        self.assertEqual([r["offset"] for r in result["guid_references"]], [0xc18])
        self.assertEqual(result["display_execution_status"], "NOT_RUN")

    @unittest.skipUnless(WX.is_file(), "local WX9100 ROM required")
    def test_dry_run_rejects_allowlisted_overlap_with_psp_directory(self):
        raw = WX.read_bytes()
        report = analyze_rom(raw)
        offset = report["psp"]["directory"]["offset"]
        policy = {"allowed_ranges": [(offset, offset + 1)], "checksum_offset": 511}
        with self.assertRaisesRegex(RomError, "protected firmware overlap"):
            dry_run(raw, report, [{"offset": offset, "before": raw[offset], "after": raw[offset] ^ 1}], policy)

    @unittest.skipUnless(WX.is_file(), "local WX9100 ROM required")
    def test_display_and_gfx_decoder(self):
        data = WX.read_bytes()
        atom = analyze_rom(data)["atom"]
        tables = {t["name"]: t for t in atom["data_tables"]}
        self.assertEqual(tables["gfx_info"]["fields"]["max_shader_engines"]["value"], 4)
        chains = [x for x in tables["displayobjectinfo"]["children"] if x["name"].startswith("record_chain")]
        self.assertEqual(len(chains), 15)
        self.assertEqual(chains[0]["children"][0]["fields"]["i2c_id"]["value"], 0x90)
        self.assertEqual(chains[-1]["children"][0]["fields"]["connector_count"]["value"], 6)

    @unittest.skipUnless(WX.is_file(), "local WX9100 ROM required")
    def test_branch_intake_identity_and_no_flashable_artifact(self):
        raw = WX.read_bytes()
        report = analyze_rom(raw)
        result = plan("pro", ["gop", "gop"], report, "D05133")
        self.assertFalse(result["flashable"])
        self.assertEqual(len(result["modules"]), 1)
        with self.assertRaises(RomError):
            plan("stock", ["voltage"], report, "D05133")

    @unittest.skipUnless(WX.is_file(), "local WX9100 ROM required")
    def test_powerplay_edit_preview_and_stale_preimage(self):
        raw = WX.read_bytes()
        report = analyze_rom(raw)
        patch = edit_plan(raw, report, "gfxclk/entry[0]/clock", 84000, 85200)
        self.assertFalse(patch["flashable"])
        self.assertEqual(patch["field"]["value"], 85200)
        self.assertEqual(patch["field"]["proposed_value"], 84000)
        with self.assertRaises(RomError):
            edit_plan(raw, report, "gfxclk/entry[0]/clock", 84000, 100)
        with self.assertRaises(RomError):
            edit_plan(raw, report, "power_tune/hotspot_limit", 120, 105)


class TestEvidence(unittest.TestCase):
    def test_stability_rejects_wrong_output_and_missing_fault_evidence(self):
        row = {"seconds": 0, "max_temp_mC": 50000, "correct": True, "fault": False}
        self.assertEqual(assess([row], "initial", 70000)["status"], "PASS")
        self.assertEqual(assess([row], "short", 70000)["status"], "NOT_RUN")
        self.assertEqual(assess([{**row, "correct": False}], "initial", 70000)["status"], "FAIL")
        self.assertEqual(assess([{**row, "fault": None}], "initial", 70000)["status"], "BLOCKED")
        self.assertEqual(assess([row, {**row, "seconds": 6}], "initial", 70000)["status"], "BLOCKED")

    def test_autotune_scores_only_matched_certified_and_restored(self):
        row = {"fingerprint": FINGERPRINT, "workload_sha256": "x", "cap_uW": 110000000,
               "restored": True, "certification": {"status": "PASS"},
               "repeated_throughput": [20, 20, 20], "repeated_power_W": [100, 100, 100]}
        better = {**row, "cap_uW": 95000000, "repeated_power_W": [90, 90, 90]}
        wrong = {**better, "cap_uW": 85000000, "fingerprint": "other"}
        untried = {**better, "cap_uW": 85000000, "certification": {"status": "NOT_RUN"}}
        ranked = rank_trials(row, [better, wrong, untried], "efficiency")
        self.assertEqual(ranked["cap_uW"], 95000000)
        self.assertEqual(ranked["eligible_trials"], 1)
        self.assertEqual(power_ladder(100, 82, 5, 8), [95, 90, 85])

    def test_placement_cannot_merge_or_double_book_devices(self):
        devices = [{"identity": {"bdf": f"0000:0{i}:00.0"}, "fingerprint": str(i)*64,
                    "telemetry": {"mem_info_vram_total": "16", "mem_info_vram_used": "1", "numa_node": "0"}}
                   for i in (3,4)]
        jobs = [{"job": "too_big", "bytes": 20}, {"job": "a", "bytes": 10},
                {"job": "b", "bytes": 10}, {"job": "c", "bytes": 1}]
        for row in devices:
            row["access"]={"scope":"synthetic_fixture","bdf":row["identity"]["bdf"],"identity":row["identity"].copy(),"status":"ACCESSIBLE","render":{"status":"PASS"}}
        result = assign(devices, jobs)
        self.assertEqual([x["status"] for x in result], ["BLOCKED", "PLANNED", "PLANNED", "BLOCKED"])
        self.assertNotEqual(result[1]["bdf"], result[2]["bdf"])

    def test_profile_rejects_synthetic_incomplete_and_unsupported_evidence(self):
        with tempfile.TemporaryDirectory() as location:
            evidence = Path(location) / "evidence.json"
            row = {"hardware": "synthetic", "fingerprint": FINGERPRINT, "firmware_sha256": "c"*64,
                   "settings": {}, "stages": {}}
            evidence.write_text(json.dumps(row))
            with self.assertRaisesRegex(ValueError, "physical-card"):
                reviewed_profile(FINGERPRINT, "Factory", evidence)
            evidence.write_text(json.dumps({**row, "hardware": "physical", "settings": {"voltage": 1}}))
            with self.assertRaisesRegex(ValueError, "unsupported"):
                reviewed_profile(FINGERPRINT, "Eco", evidence)
            evidence.write_text(json.dumps({**row, "hardware": "physical"}))
            with self.assertRaisesRegex(ValueError, "certification"):
                reviewed_profile(FINGERPRINT, "Factory", evidence)

    def test_reservation_excludes_busy_gpu_until_explicit_release(self):
        gpu = {"identity": {"bdf": BDF}, "fingerprint": FINGERPRINT,
               "telemetry": {"mem_info_vram_total": "16", "mem_info_vram_used": "0"}}
        with tempfile.TemporaryDirectory() as location:
            state = Path(location)
            job = [{"job": "alpha", "bytes": 3}]
            gpu["access"]={"scope":"synthetic_fixture","bdf":BDF,"identity":gpu["identity"].copy(),"status":"ACCESSIBLE","render":{"status":"PASS"}}
            first = reserve(state, [gpu], job)
            self.assertEqual(first["jobs"][0]["fingerprint"], FINGERPRINT)
            second = reserve(state, [gpu], [{"job": "beta", "bytes": 3}])
            self.assertEqual(second["status"], "BLOCKED")
            release(state, first["reservation_id"])
            third = reserve(state, [gpu], [{"job": "beta", "bytes": 3}])
            self.assertEqual(third["status"], "PASS")

    def test_cooling_fails_closed_on_missing_sensors_and_tach(self):
        limits = {"temp1_input": 75000}
        self.assertEqual(advisory({}, limits, 1200, 1000)["action"], "suspend_workload")
        self.assertEqual(advisory({"temp1_input": 71000}, limits, 1200, 1000)["action"],
                         "request_max_external_cooling")
        self.assertEqual(advisory({"temp1_input": 50000}, limits, None, 1000)["action"], "suspend_workload")


class TestDashboard(unittest.TestCase):
    def test_inventory_and_rejects_alternate_host_and_writes(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                with patch("dashboard.__main__.inventory", return_value={"devices": []}):
                    for method, path, headers, expected in (
                            ("GET", "/api/devices", {}, 200),
                            ("GET", "/api/devices", {"Host": "external.test"}, 403),
                            ("POST", "/api/devices", {}, 501)):
                        conn = HTTPConnection("127.0.0.1", server.server_port)
                        conn.request(method, path, headers=headers)
                        response = conn.getresponse()
                        self.assertEqual(response.status, expected)
                        if expected == 200:
                            self.assertEqual(json.loads(response.read()), {"devices": []})
                        conn.close()
            finally:
                server.shutdown()
                worker.join()
