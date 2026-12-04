"""Validate Phase7/7B task coverage and separate implementation/execution evidence."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=json.loads((ROOT/'docs/phase7-tasks.json').read_text())
rows=source['tasks'];ids={r['id'] for r in rows}
assert len(ids)==len(rows)
allowed={'VERIFIED','IMPLEMENTED_UNVERIFIED','PARTIAL','BLOCKED','UNSUPPORTED','NOT_RUN'}
for task in rows:
    assert task['implementation_status'] in allowed and task['execution_status'] in {'PASS','FAIL','BLOCKED','NOT_RUN'},task['id']
    assert task['scope'] in {'STATIC','BUILD','SYNTHETIC','CPU','PHYSICAL_PENDING'}
    assert not set(task['dependencies'])-ids
    assert task['source_files'] and task['test_files'] and task['remaining_work']
    for name in task['source_files']+task['test_files']+task['evidence']:
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT) and path.is_file(),name
assert source['physical_gpu_execution']=='NOT_RUN'
for phase in ('7','7B'):
    assert {section for t in rows for section in t['requirements'].get(phase,[])}==set(range(1,11)),phase
print(f'PASS: {len(rows)} Phase7/7B tasks cover all20 requirement sections without physical certification.')
