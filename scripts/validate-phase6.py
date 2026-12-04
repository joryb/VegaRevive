"""Verify the task ledger separates implementation and execution evidence."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
IMPLEMENTATION={'IMPLEMENTED','PARTIAL','EXPERIMENTAL','BLOCKED','NOT_IMPLEMENTED'}
EXECUTION={'STATIC_VERIFIED','BUILD_PASS','STARTUP_PASS','CPU_NUMERICAL_PASS','SYNTHETIC_PASS','GPU_NUMERICAL_PASS','GPU_BENCHMARK_PASS','MULTI_GPU_PASS','FAIL','BLOCKED','NOT_RUN'}
r=json.loads((ROOT/'docs/phase6-tasks.json').read_text());rows=r['tasks'];ids={t['id'] for t in rows}
assert len(ids)==len(rows)
for row in rows:
 assert row['implementation_status'] in IMPLEMENTATION and row['execution_status'] in EXECUTION,row['id']
 assert not set(row['dependencies'])-ids and row['physical_validation_requirements'],row['id']
 assert row['test_files'] and row['source_files'],row['id']
 for name in row['source_files']+row['test_files']+row['supporting_evidence']:
  target=(ROOT/name).resolve();assert target.is_relative_to(ROOT) and target.is_file(),name
print(f'PASS: {len(rows)} Phase6 tasks have explicit implementation, evidence and physical requirements.')
