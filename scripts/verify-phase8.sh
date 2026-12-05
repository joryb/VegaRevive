#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase7.sh
python3 -m unittest discover -s tests -p 'test_phase8*.py' -v
python3 -m inference.comfy.environment --help >/dev/null
python3 -m inference.comfy.operator_probe --help >/dev/null
python3 -m inference.benchmark --help >/dev/null
python3 -m control.access --help >/dev/null
python3 scripts/validate-phase8.py
while IFS= read -r -d '' source; do bash -n "$source"; done < <(find . -type f -name '*.sh' -not -path './.git/*' -print0)
