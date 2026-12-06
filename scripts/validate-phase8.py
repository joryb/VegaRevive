"""Check Phase8 evidence boundaries, source pointers and deterministic locks."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from inference.comfy.environment import specification
from sdk.bundle import VERSION
ledger=json.loads((ROOT/'docs/phase8-tasks.json').read_text());rows=ledger['tasks'];ids={r['id'] for r in rows}
assert len(ids)==len(rows) and ledger['physical_gpu_execution']=='NOT_RUN'
# This is historical Phase8 evidence. New SDK versions retain the old receipts
# and regressions; their own validator must assert the current exact version.
assert ledger['overall']=='PARTIAL' and re.fullmatch(r'0\.(?:[89]|[1-9][0-9]+)\.0-dev',VERSION)
assert json.loads((ROOT/'benchmarks/phase8/sdk.json').read_text())['version']=='0.8.0-dev'
for r in rows:
    assert r['implementation_status'] in {'VERIFIED','IMPLEMENTED_UNVERIFIED','PARTIAL','BLOCKED','UNSUPPORTED'}
    assert r['execution_status'] in {'PASS','FAIL','BLOCKED','NOT_RUN','UNSUPPORTED'}
    assert r['final_status']==r['execution_status'] and r['hardware_validation']=='NOT_RUN'
    assert r['acceptance_criteria'] and r['remaining_blockers'] and not set(r['dependencies'])-ids
    assert r['implementation_commit'] is None or re.fullmatch('[a-f0-9]{40}',r['implementation_commit'])
    for name in r['source_files']+r['test_files']+r['evidence']:
        p=(ROOT/name).resolve();assert p.is_relative_to(ROOT) and p.is_file(),name
def dependencies(name,visited):
    assert name not in visited,'dependency cycle'
    row=next(r for r in rows if r['id']==name)
    for dependency in row['dependencies']:dependencies(dependency,visited|{name})
for name in ids:dependencies(name,set())
for profile in ('headless-api','full'):specification(profile)
build=json.loads((ROOT/'benchmarks/phase8/kernels-build.json').read_text())
assert build['scope']=='NATIVE_GFX900_COMPILE_AND_ISA_INSPECTION' and build['gpu_correctness']==build['gpu_performance']=='NOT_RUN'
for name,digest in build['source_sha256'].items():assert sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
assert build['instruction_counts']['v_pk_add_f16']>0 and build['instruction_counts']['v_fma_f32']>0
report=json.loads((ROOT/'benchmarks/phase8/upstream-operators-cpu.json').read_text())
assert report['status']=='PASS' and report['scope']=='CPU_UPSTREAM_OPERATOR_COMPARISON'
assert report['gpu_execution']==report['h3_model_compatibility']=='NOT_RUN' and not report['model_weights_downloaded']
assert len(report['measurements'])==15 and sum(r['elements'] for r in report['measurements'])==5261
assert all(r['status']=='PASS' and r['max_abs_error']>=0 for r in report['measurements'])
comfy=json.loads((ROOT/'benchmarks/phase8/comfy-cpu.json').read_text())
assert comfy['scope']=='CPU_WORKFLOW_EXECUTION' and comfy['pixels_checked']==4096 and comfy['gpu_execution']=='NOT_RUN'
print(f'PASS: {len(rows)} Phase8 tasks preserve separate implementation, CPU/build and physical evidence.')
