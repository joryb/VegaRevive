"""Validate checked-in Phase10 evidence scope and source handoff; no hardware."""
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from sdk.bundle import VERSION,included

def read(name):return json.loads((ROOT/name).read_text())
assert re.fullmatch(r'0\.[0-9]+\.0-dev',VERSION) and int(VERSION.split('.')[1])>=10
assert read('benchmarks/phase10/sdk.json')['version']=='0.10.0-dev'
ledger=read('docs/phase10-tasks.json');tasks=ledger['tasks'];ids={t['id'] for t in tasks}
assert ledger['overall']=='PARTIAL' and ledger['baseline_commit']=='2e4a2c7187865c76cbecaae0708b0b15e6e00b3d'
assert ledger['physical_execution']=='NOT_RUN' and len(ids)==len(tasks)
by_id={r['id']:r for r in tasks}
def visit(name,seen):
    assert name not in seen,'dependency cycle'
    for dep in by_id[name]['dependencies']:visit(dep,seen|{name})
for task in tasks:
    assert task['status'] in {'PASS','FAIL','BLOCKED','NOT_RUN','NOT_APPLICABLE'}
    assert task['implementation_status'] in {'IMPLEMENTED','PARTIAL','BLOCKED','UNKNOWN'}
    assert task['acceptance_criteria'] and task['remaining_blockers'] and task['physical_validation']=='NOT_RUN'
    assert not set(task['dependencies'])-ids
    assert task['implementation_commit'] is None or re.fullmatch('[a-f0-9]{40}',task['implementation_commit'])
    for name in task['source_files']+task['test_files']+task['evidence']:
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT) and path.is_file(),name
    visit(task['id'],set())
rea=read('firmware/analysis/phase10/rea-verification.json')
assert rea['status']=='PASS' and rea['physical_execution']=='NOT_RUN' and not rea['connected_legacy_mcp_reconfigured']
assert {x['procedure'] for x in rea['runs']}=={'0x14e4','0x15c4'}
assert all(x['ghidra_version']=='12.1.4' and x['output_validation']['status']=='PASS' and not x['hardware_write_authority'] for x in rea['runs'])
for name,word in [('mi25',0x13600),('wx9100',0x1b600)]:
    trace=read(f'firmware/analysis/phase10/{name}-umc-trace.json')
    assert trace['physical_execution']=='NOT_RUN' and not trace['hardware_write_authority']
    row=next(x for x in trace['rows'] if x['selector']==0)
    assert row['value']['value']==word and row['physical_register_semantics']=='UNKNOWN' and not row['modification_eligible']
    mapped=read(f'firmware/analysis/phase10/{name}-integrity.json')
    assert mapped['signature_verification']=='UNKNOWN' and not mapped['hardware_write_authority']
    assert all(x['cryptographic_coverage']=='UNKNOWN' and not x['mutation_authorized'] for x in mapped['tables'])
hip=read('benchmarks/phase10/hip-startup.json')
assert hip['status']=='PASS' and hip['gpu_execution']=='NOT_RUN' and not hip['production_qualified']
assert all(x['loader_status']=='PASS' for x in hip['binaries'])
assert next(x for x in hip['binaries'] if x['binary']=='llama-bench')['startup_status']=='NOT_RUN'
status=read('benchmarks/phase10/STATUS.json')
assert status['physical_execution']==status['firmware_writes']==status['runtime_tuning']=='NOT_RUN'
assert status['host_driver_changes'] is False
assert included('firmware/rea_mcp.mjs') and included('benchmarks/phase10/platform-protocol.json')
print(f'PASS: {len(tasks)} Phase10 tasks; actual offline analysis/startup separated from physical qualification.')
