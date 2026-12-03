"""Firmware, Windows parser and optimization regression tests with synthetic evidence."""
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import io
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from zipfile import ZipFile
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import threading
from unittest.mock import patch
from firmware.parser import analyze_rom, RomError
from firmware.research import graph, profile, sealed, verify_profile, PROFILES
from drivers.windows.inf import inspect as parse_inf, match
from drivers.windows.package import extracted, pe
from control.evaluate import evaluate
from control.platform import windows_report
from validation.research_queue import queue
from dashboard.__main__ import Handler
from firmware.universal import plan as universal_plan
from compute.opencl_probe import select as select_opencl, run as run_opencl, BDF

fixture = import_module("test_phase3_firmware")
INF = b'''[Version]
Signature="$Windows NT$"
Class=Display
DriverVer=12/11/2025,31.0.21924.61
CatalogFile=sample.cat
[Manufacturer]
%Maker%=Models,NTamd64.10.0...19041
[Models.NTamd64.10.0...19041]
%WX%=Install,PCI\\VEN_1002&DEV_6861&REV_00
"Guest; literal"=Guest,PCI\\VEN_1002&DEV_686C
[Install.Services]
AddService=example,2,Service
[Service]
ServiceBinary=%12%\\driver.sys
[Strings]
Maker="AMD fixture"
WX="WX fixture"
'''


class FirmwareResearch(unittest.TestCase):
    def test_all_profiles_deterministic_and_unqualified(self):
        raw = fixture.synthetic_rom()
        for name in PROFILES:
            first = profile(raw, name, "synthetic D05133")
            self.assertEqual(first, profile(raw, name, "synthetic D05133"))
            self.assertFalse(first["flashable"])
            self.assertEqual(first["qualification_status"], "BLOCKED")
            self.assertEqual(verify_profile(raw, first)["status"], "PASS")
        raw[0x26] = 0x61
        fixture.checksum(raw)
        with self.assertRaisesRegex(RomError, "native MI25"):
            profile(raw, "UNIVERSAL-NATIVE", "synthetic workstation")

    def test_edit_roundtrip_and_tampering_rejected_even_when_resealed(self):
        raw = fixture.synthetic_rom()
        request = fixture.request(raw, {"path": "gfxclk/entry[0]/clock", "expected_raw": 80000, "value": 79000})
        result = profile(raw, "COMPUTE-ECO", "synthetic", request)
        self.assertEqual(result["round_trip"], "PASS")
        self.assertNotEqual(result["source_sha256"], result["preview_sha256"])
        changed = deepcopy(result)
        changed["proposed_modifications"]["changes"][0]["after"] ^= 1
        with self.assertRaisesRegex(RomError, "digest"):
            verify_profile(raw, changed)
        changed["manifest_sha256"] = sealed({k:v for k,v in changed.items() if k!="manifest_sha256"})
        with self.assertRaisesRegex(RomError, "reconstruction"):
            verify_profile(raw, changed)
        with self.assertRaises(RomError):
            profile(raw, "STOCK", "synthetic", request)

    def test_dependency_table_revision_and_donor_checks(self):
        base = analyze_rom(fixture.synthetic_rom())
        donor = deepcopy(base)
        donor["sha256"] = "e"*64
        donor["atom"]["data_tables"][0]["revision"] = [99, 9]
        report = graph(base, ["core_clock"], {"donor":donor})
        self.assertEqual(report["hardware_qualification"], "BLOCKED")
        self.assertTrue(report["unresolved"])
        self.assertIn("board_power", report["unresolved"])
        self.assertTrue(any(f["classification"] == "UNKNOWN" and f["data_type"] == "unknown_bytes"
                            for f in report["fields"]))
        self.assertTrue(any(x.get("reason")=="table revisions differ" for x in report["incompatibilities"]))
        with self.assertRaises(RomError):
            graph(base, ["unrecognized"])

    def test_transitive_dependency_cycle_is_rejected(self):
        base = analyze_rom(fixture.synthetic_rom())
        class CyclicCatalog:
            def read_text(self):
                return json.dumps({"modules": {"a": ["b"], "b": ["a"]}})
        with patch("firmware.research.CATALOG", CyclicCatalog()), self.assertRaisesRegex(RomError, "cyclic"):
            graph(base, ["a"])

    def test_universal_mask_change_is_rejected_with_original_bytes_retained(self):
        root=Path(__file__).resolve().parents[1]/"firmware/analysis/phase2"
        mi=json.loads((root/"mi25-community.json").read_text())
        wx=json.loads((root/"wx9100.json").read_text())
        # A fabricated report cannot bind different byte inputs.
        with self.assertRaisesRegex(RomError,"digest"):
            universal_plan(b"fabricated",mi,b"fabricated",wx,"UNIVERSAL-DISPLAY")
        raw = fixture.synthetic_rom()
        forged = analyze_rom(raw)
        forged["atom"]["header"]["fields"]["bios_segment_address"]["value"] ^= 1
        with self.assertRaisesRegex(RomError,"structures differ"):
            universal_plan(raw,forged,raw,analyze_rom(raw),"UNIVERSAL-NATIVE")


class WindowsAnalysis(unittest.TestCase):
    def test_models_utf16_decorations_services_and_pci_component_matching(self):
        for raw in (INF, INF.decode().encode("utf-16")):
            report = parse_inf(raw)
            self.assertEqual(report["models"][0]["description"], "WX fixture")
            self.assertEqual(len(report["dependencies"]), 2)
            self.assertFalse(match(report,"PCI\\VEN_1002&DEV_6860&REV_00"))
            self.assertEqual(len(match(report,"PCI\\VEN_1002&DEV_6861&SUBSYS_12341002&REV_00")),1)
            self.assertFalse(match(report,"PCI\\VEN_1002&DEV_6861&REV_01"))
            self.assertIn("ntamd64", report["models"][0]["section"])

    def test_inf_only_models_referenced_by_manufacturer_are_matches(self):
        extra = INF + b'\n[Unused]\nInjected=Install,PCI\\VEN_1002&DEV_6860\n'
        self.assertFalse(match(parse_inf(extra),"PCI\\VEN_1002&DEV_6860"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            match(parse_inf(INF), "PCI\\VEN_1002&DEV_6861&DEV_6860")

    def test_zip_traversal_symlink_duplicate_and_malformed_pe_fail(self):
        with tempfile.TemporaryDirectory() as root:
            file=Path(root)/"bad.zip"
            for member in ("../escape", "/absolute", "C:\\escape"):
                with ZipFile(file,"w") as z: z.writestr(member,b"bad")
                with self.assertRaises(ValueError):
                    with extracted(file): pass
            with ZipFile(file,"w") as z:
                z.writestr("driver.inf",INF); z.writestr("DRIVER.INF",INF)
            with self.assertRaises(ValueError):
                with extracted(file): pass
        raw=bytearray(64);raw[:2]=b"MZ";raw[60:64]=(0xffffffff).to_bytes(4,"little")
        with self.assertRaises(ValueError): pe(raw)

    def test_windows_import_is_historical_and_cannot_certify(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"report.json"
            p.write_text(json.dumps({"schema":1,"scope":"windows_read_only_observation",
                                     "devices":[{"hardware_qualification":"PASS"}]}))
            result=windows_report(p)
            self.assertFalse(result["live"])
            self.assertEqual(result["devices"][0]["hardware_qualification"],"NOT_RUN")

    def test_read_only_dashboard_import_does_not_require_linux_authority_modules(self):
        result = subprocess.run([sys.executable,"-c",
                                 "import sys; sys.modules['pwd']=None; sys.modules['fcntl']=None; import dashboard.__main__"],
                                capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr.decode())

    def test_actual_analyzed_packages_have_distinct_ids(self):
        candidates=json.loads((Path(__file__).resolve().parents[1]/"drivers/windows/candidates.json").read_text())
        azure,pro=candidates["candidates"]
        self.assertEqual(azure["matches"]["6860"],[])
        self.assertEqual(pro["matches"]["6860"],[])
        self.assertEqual(len(azure["matches"]["686C"]),1)
        self.assertEqual(len(pro["matches"]["6861"]),1)

    def test_dashboard_research_view_is_read_only_and_host_bound(self):
        with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
            worker=threading.Thread(target=server.serve_forever);worker.start()
            try:
                with patch("dashboard.__main__.research_snapshot",return_value={"hardware_qualification":"BLOCKED"}):
                    for headers,status in (({},200),({"Host":"external.invalid"},403)):
                        connection=HTTPConnection("127.0.0.1",server.server_port)
                        connection.request("GET","/api/research",headers=headers)
                        response=connection.getresponse()
                        self.assertEqual(response.status,status)
                        if status==200:
                            self.assertEqual(json.loads(response.read())["hardware_qualification"],"BLOCKED")
                        connection.close()
            finally:
                server.shutdown();worker.join()


class OptimizationAndQualification(unittest.TestCase):
    @staticmethod
    def baseline():
        return {"scope":"synthetic","status":"PASS","restored":True,"correct":True,"policy_admitted":True,
                "driver_faults":[],"fingerprint":"sim-a","workload_sha256":"f"*64,
                "limits":{"power_W":150,"temperature_C":80,"clock_MHz":1500},
                "samples":[{"throughput":100,"power_W":100,"temperature_C":60,"clock_MHz":1100,
                            "correct":True,"cooling_ok":True} for _ in range(3)]}

    def test_all_objectives_deterministic_and_unhealthy_trials_rejected(self):
        baseline=self.baseline()
        good=deepcopy(baseline)
        for s in good["samples"]: s["power_W"]=90
        bad=deepcopy(good);bad["samples"][0]["temperature_C"]=float("nan")
        fault=deepcopy(good);fault["driver_faults"]=["reset"]
        scope=deepcopy(good);scope["scope"]="physical_gpu"
        restore=deepcopy(good);restore["restored"]=False
        for obj in ("throughput","efficiency","min_power","stability","balanced"):
            result=evaluate(baseline,[good,bad,fault,scope,restore],obj)
            self.assertEqual(result,evaluate(baseline,[good,bad,fault,scope,restore],obj))
            self.assertEqual(result["selection"],0)
            self.assertEqual(len(result["rejected"]),4)
            self.assertEqual(result["hardware_certification"],"NOT_RUN")

    def test_missing_earlier_stages_or_synthetic_claims_block_later_passes(self):
        forged={"universal":{"status":"PASS","scope":"windows_gpu","binding":{"board":"a","firmware_sha256":"f"*64,"device":"b"},
                             "evidence_sha256":"e"*64}}
        results=queue("windows",forged)
        self.assertTrue(all(r["status"]=="BLOCKED" for r in results["records"]))
        record=deepcopy(forged["universal"]);record["scope"]="synthetic"
        results=queue("windows",{"board":record})
        self.assertEqual(results["records"][0]["status"],"BLOCKED")

    def test_malformed_evidence_and_optimizer_samples_fail_closed(self):
        for records in ([], {"board": None}, {"unknown_stage": {}}):
            with self.assertRaises(ValueError):
                queue("windows", records)
        for binding in (None, [], "untrusted"):
            result = queue("windows", {"board": {"binding": binding}})
            self.assertEqual(result["records"][0]["status"], "BLOCKED")
        malformed = deepcopy(self.baseline())
        malformed["limits"] = None
        result = evaluate(self.baseline(), [None, [], malformed], "efficiency")
        self.assertEqual(len(result["rejected"]), 3)
        self.assertIsNone(result["selection"])


class CrossPlatformNumerics(unittest.TestCase):
    def test_sdk_contains_windows_tools_and_excludes_proprietary_binaries(self):
        from sdk.bundle import included
        for name in ("drivers/windows/inf.py", "drivers/windows/candidates.json", "windows/diagnose.ps1"):
            self.assertTrue(included(name))
        for name in ("drivers/windows/archive.exe", "drivers/windows/driver.sys", "firmware/original/card.rom"):
            self.assertFalse(included(name))

    def test_opencl_selection_never_uses_implicit_cpu_fallback(self):
        cpu = (1, {"device_type": 2, "vendor_id": 0x1002, "pci": None})
        gpu = (2, {"device_type": 4, "vendor_id": 0x1002, "pci": "0000:03:00.0"})
        self.assertEqual(select_opencl([cpu, gpu], "0000:03:00.0", False), gpu)
        self.assertEqual(select_opencl([cpu, gpu], None, True), cpu)
        for rows in ([cpu], [gpu, gpu]):
            with self.assertRaises(ValueError):
                select_opencl(rows, "0000:03:00.0", False)
        self.assertIsNone(BDF.fullmatch("0000:03:ff.0"))
        with patch("compute.opencl_probe.library", side_effect=OSError("missing ICD")):
            with self.assertRaises(OSError):
                run_opencl("0000:03:00.0")

    def test_opencl_worker_checks_outputs_and_releases_after_failure(self):
        import ctypes as C
        from compute.opencl_probe import KERNEL
        class FakeOpenCL:
            # All execution in this test is a synthetic ABI fixture.
            def __init__(self, corrupt=False): self.released=[]; self.corrupt=corrupt
            def __getattr__(self, name):
                if name.startswith("clCreate"):
                    return lambda *args: 42
                if name.startswith("clRelease"):
                    def release(resource): self.released.append(name); return 0
                    return release
                if name == "clEnqueueReadBuffer":
                    def read(*args):
                        for i in range(64): args[5][i] = i*2+1
                        if self.corrupt: args[5][0] = float('nan')
                        return 0
                    return read
                return lambda *args: 0
        identity = {"device_type": 2, "vendor_id": 0, "pci": None}
        for corrupt in (False, True):
            api=FakeOpenCL(corrupt)
            with patch("compute.opencl_probe.library",return_value=api), patch("compute.opencl_probe.devices",return_value=[(1,identity)]):
                if corrupt:
                    with self.assertRaisesRegex(ValueError,"numerical mismatch"):
                        run_opencl(cpu=True)
                else:
                    result=run_opencl(cpu=True)
                    self.assertEqual(result["scope"], "cpu_fixture")
                    self.assertEqual(result["kernel_sha256"],sha256(KERNEL).hexdigest())
            self.assertEqual(api.released,["clReleaseKernel","clReleaseProgram","clReleaseMemObject",
                                           "clReleaseCommandQueue","clReleaseContext"])
