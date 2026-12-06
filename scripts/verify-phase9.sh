#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase8.sh
python3 -m unittest discover -s tests -p 'test_phase9*.py' -v
for module in firmware.smu_commands firmware.smu_tables firmware.consumers firmware.display_compat firmware.features control.capabilities validation.display rocm.resources drivers.windows inference.hip_package; do
    python3 -m "$module" --help >/dev/null
done
python3 scripts/validate-phase9.py
python3 -m firmware.features matrix | cmp - benchmarks/phase9/firmware-features.json
if command -v pwsh >/dev/null; then
    pwsh -NoLogo -NoProfile -File tests/windows-phase9-smoke.ps1
else
    echo 'NOT_RUN: PowerShell synthetic collector smoke (pwsh unavailable; Windows CI runs it)'
fi
if [[ -n "${VEGAREVIVE_P9_SOURCES:-}" ]]; then
    python3 -m firmware.smu_commands generate "$VEGAREVIVE_P9_SOURCES" | cmp - firmware/analysis/phase9/smu-commands.json
fi
