"""Check Phase11 source/evidence boundaries without executing runtimes or GPUs."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from sdk.bundle import VERSION,included
from rocm.community import load,record

def read(name):return json.loads((ROOT/name).read_text())
assert VERSION=='0.11.0-dev'
ledger=read('docs/phase11-tasks.json');tasks=ledger['tasks'];by_id={t['id']:t for t in tasks}
assert len(tasks)==len(by_id) and ledger['overall']=='PARTIAL' and ledger['hardware_execution']=='NOT_RUN'
assert ledger['starting_commit']=='c616d1c6aa5246b8f794d0a66cb0c833bfb6bb04'
def visit(name,seen):
    assert name not in seen,'task dependency cycle'
    for dep in by_id[name]['dependencies']:visit(dep,seen|{name})
for task in tasks:
    assert task['status'] in ('PASS','FAIL','BLOCKED','NOT_RUN','PARTIAL')
    assert task['acceptance_criteria'] and task['remaining_blockers'] and task['hardware_execution']=='NOT_RUN'
    for name in task['source_files']+task['test_files']+task['evidence']:
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT) and path.is_file(),name
        assert included(name),name
    visit(task['id'],set())
images=load();assert images['source_commit']=='0d2927aeaa88b015471d2cb3c6879c17ee30d774'
assert len(images['images'])==7 and not images['production_qualified']
for name in images['images']:
    row=record(name);assert row['hardware_execution']=='NOT_RUN' and not row['native_architecture_verified']
firmware=read('firmware/analysis/phase11/comparison-receipt.json')
assert firmware['inputs_unchanged'] and not firmware['hardware_write_authority'] and not firmware['flashable']
assert firmware['inputs']['wx_padded']['sha256']=='f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779'
audit=read('benchmarks/phase11/runtime-audit.json')
assert audit['status']=='PASS' and audit['hardware_execution']=='NOT_RUN' and audit['gpu_speedup'] is None
assert audit['source_audit']['license_clearance']=='NOT_ESTABLISHED' and not audit['source_audit']['community_code_copied']
deployment=read('benchmarks/phase11/deployment.json')
assert deployment['status']=='PASS' and deployment['performance']=='NOT_RUN' and not deployment['host_driver_changes']
for version in ('6.4.4','7.2.1'):
    profile=deployment['profiles'][version]
    assert profile['stage_status']==profile['passive_loader_status']=='PASS'
    assert profile['image_completeness']=='PARTIAL_IMAGE' and profile['base_layer_prefix_verified']
    assert profile['gpu_execution']==profile['application_execution']==profile['runtime_initialization']=='NOT_RUN'
assert included('kernels/mxfp4_unpack.h') and included('benchmarks/community.py')
print(f'PASS: {len(tasks)} Phase11 tasks; community/source/compiler/CPU/loader evidence remains separate from hardware.')
