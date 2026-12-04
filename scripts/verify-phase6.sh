#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase5.sh
bash scripts/verify-phase5b.sh
python3 -m unittest discover -s tests -p 'test_phase6*.py' -v
python3 -m drivers.windows report >/dev/null
python3 -m validation.stock --help >/dev/null
if command -v pwsh >/dev/null; then
    pwsh -NoLogo -NoProfile -File tests/windows-telemetry-smoke.ps1
fi
python3 scripts/validate-phase6.py
python3 -m control.engine --help >/dev/null
python3 -m compute.model_qualification --help >/dev/null
