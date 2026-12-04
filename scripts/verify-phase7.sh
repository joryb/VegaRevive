#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase6.sh
python3 -m unittest discover -s tests -p 'test_phase7*.py' -v
python3 -m compute.runtime discover >/dev/null
python3 -m validation.commission procedure >/dev/null
python3 -m inference.comfy audit >/dev/null
./install.sh --dry-run >/dev/null
python3 scripts/validate-phase7.py
