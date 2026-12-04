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

    def test_prior_tracking_validator_inputs_are_preserved(self):
        for name in ('docs/phase2-coverage.json','docs/phase3-tasks.json',
                     'docs/phase4-coverage.json','docs/phase5-tasks.json'):
            document=json.loads((ROOT/name).read_text())
            for task in document.get('requirements',document.get('tasks',[])):
                for key in ('source_files','tests','evidence'):
                    for candidate in task.get(key,[]):
                        if isinstance(candidate,str) and (ROOT/candidate).is_file():
                            self.assertTrue(included(candidate),candidate)

    def test_knowledge_graph_text_inputs_are_included_without_raw_images(self):
        for path in (ROOT/'firmware/analysis').rglob('*'):
            if path.is_file() and path.suffix in {'.json','.md','.txt','.c','.tsv'}:
                self.assertTrue(included(path.relative_to(ROOT).as_posix()),str(path))
        for path in ('firmware/analysis/uefi-driver.efi','firmware/analysis/card.rom',
                     'firmware/analysis/psp.bin'):
            self.assertFalse(included(path),path)

    def test_test_directory_does_not_admit_proprietary_or_executable_artifacts(self):
        for name in ('tests/card.rom','tests/driver.sys','tests/auth.env','tests/driver.exe',
                     'firmware/original/MI25-A.rom','firmware/analysis/image.bin'):
            self.assertFalse(included(name),name)

if __name__=='__main__':unittest.main()
