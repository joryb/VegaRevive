"""SDK source inclusion must support the verification commands it ships."""
import json
from pathlib import Path
import unittest
from sdk.bundle import included

ROOT=Path(__file__).resolve().parents[1]

class SDKVerificationInputs(unittest.TestCase):
    def test_phase6_ledger_references_are_included(self):
        ledger=json.loads((ROOT/'docs/phase6-tasks.json').read_text())
        for task in ledger['tasks']:
            for name in task['source_files']+task['test_files']+task['supporting_evidence']:
                self.assertTrue(included(name),name)
        for name in ('scripts/verify-phase6.sh','scripts/validate-phase6.py','hip/collector_common.hpp',
                     'tests/test_phase6_sdk.py','tests/windows-compute-smoke.ps1'):
            self.assertTrue(included(name),name)

    def test_test_directory_does_not_admit_proprietary_or_executable_artifacts(self):
        for name in ('tests/card.rom','tests/driver.sys','tests/auth.env','tests/driver.exe',
                     'firmware/original/MI25-A.rom','firmware/analysis/image.bin'):
            self.assertFalse(included(name),name)

if __name__=='__main__':unittest.main()
