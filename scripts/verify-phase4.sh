#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase3.sh
python3 - <<'PY'
import json
from pathlib import Path
r=json.loads(Path('docs/phase4-coverage.json').read_text())['requirements']
assert [t['section'] for t in r] == list(range(1,31))
assert len({t['id'] for t in r}) == 30
for row in r:
    assert row['status'] in {'VERIFIED','IMPLEMENTED','PARTIAL','EXPERIMENTAL','UNKNOWN','BLOCKED','NOT_RUN','PASS','FAIL'}
    assert all(Path(p).is_file() for p in row['evidence']), row
PY
python3 -m sdk.bundle plan >/dev/null
python3 -m validation.qualify plan >/dev/null
