"""Phase9 source, evidence and hardware-authority boundaries (no GPU required)."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from sdk.bundle import VERSION
from firmware.smu_commands import load
from firmware.smu_tables import layouts

assert re.fullmatch(r'0\.(?:9|[1-9][0-9]+)\.0-dev',VERSION)
assert json.loads((ROOT/'benchmarks/phase9/sdk.json').read_text())['version']=='0.9.0-dev'
ledger=json.loads((ROOT/'docs/phase9-tasks.json').read_text());tasks=ledger['tasks'];ids={r['id'] for r in tasks}
assert ledger['baseline_commit']=='0785822e3e6fc1c75c5f732aaea0abf8dbbb3581'
assert ledger['overall']=='PARTIAL' and ledger['physical_gpu_execution']=='NOT_RUN' and len(ids)==len(tasks)
by_id={r['id']:r for r in tasks}
def visit(name,seen):
    assert name not in seen,'task dependency cycle'
    for dep in by_id[name]['dependencies']:visit(dep,seen|{name})
for task in tasks:
    assert task['status'] in {'PASS','FAIL','BLOCKED','NOT_RUN','UNSUPPORTED'}
    assert task['implementation_status'] in {'IMPLEMENTED','PARTIAL','BLOCKED','UNKNOWN'}
    assert task['acceptance_criteria'] and task['remaining_blockers'] and task['physical_validation']=='NOT_RUN'
    assert not set(task['dependencies'])-ids
    assert task['implementation_commit'] is None or re.fullmatch('[a-f0-9]{40}',task['implementation_commit'])
    for name in task['source_files']+task['test_files']+task['evidence']:
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT) and path.is_file(),name
    visit(task['id'],set())
inventory=load();assert len(inventory['commands'])==96 and inventory['live_execution']=='DISABLED'
assert len(inventory['feature_bits'])==32 and len(layouts())==3
assert all(r['actual_firmware_support']=='HARDWARE_VALIDATION_REQUIRED' for r in inventory['commands'])
abi=json.loads((ROOT/'benchmarks/phase9/source-abi.json').read_text())
assert abi['status']=='PASS' and abi['scope']=='CPU_COMPILED_PINNED_SOURCE_ORACLE' and not abi['physical_write_authority']
assert abi['hardware_execution']=='NOT_RUN' and abi['vid_conversion_cases']==265
for label in ('mi25','wx9100'):
    report=json.loads((ROOT/f'firmware/analysis/phase9/{label}-consumers.json').read_text())
    assert len(report['fields'])==26 and not report['mutation_authority'] and report['smc_dpm']['consumer_status']=='UNKNOWN'
status=json.loads((ROOT/'benchmarks/phase9/STATUS.json').read_text())
assert status['hardware_execution']==status['firmware_writes']==status['runtime_tuning']=='NOT_RUN'
assert not status['host_driver_changes']
linked=json.loads((ROOT/'benchmarks/phase9/hip-linked-objects.json').read_text())
assert linked['status']=='PASS' and linked['scope']=='ALL_EXPLICIT_LINKED_HIP_FATBIN_OBJECTS'
assert linked['bundle_count']==len(linked['code_objects'])==143 and linked['all_native_gfx900']
assert all(r['native_gfx900_hsa'] and r['arch']=='gfx900' for r in linked['code_objects'])
assert linked['gpu_execution']=='NOT_RUN'
for name in ('C0339267','U0339267'):
    signature=json.loads((ROOT/f'benchmarks/phase9/windows-catalog-{name}.json').read_text())
    assert signature['inf_catalog_membership']['status']==signature['catalog_kernel_policy']['status']=='PASS'
    assert signature['mi25_gpu_execution']=='NOT_RUN' and not signature['hardware_write_authority']
print(f'PASS: {len(tasks)} Phase9 tasks; source/CPU/synthetic evidence separated from physical qualification.')
