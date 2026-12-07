#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase9.sh
python3 -m unittest discover -s tests -p 'test_phase10*.py' -v
for module in firmware.rea_env firmware.coverage inference.hip_deployment validation.platform; do
    python3 -m "$module" --help >/dev/null
done
python3 -m validation.commission procedure >/dev/null
python3 scripts/validate-phase10.py
git diff --check 2>/dev/null || { if [[ -d .git ]]; then exit 1; fi; }
