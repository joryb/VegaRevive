#!/usr/bin/env bash
# One offline verification pass. Physical loads are never implied by this check.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd -- "$root"
python3 -m unittest discover -s tests -v
while IFS= read -r file; do bash -n "$file"; done < <(
    if command -v rg >/dev/null; then rg --files -g '*.sh';
    else python3 -c 'from pathlib import Path; print("\n".join(str(p) for p in Path(".").rglob("*.sh") if not any(x in p.parts for x in (".git",".venv","__pycache__"))))'; fi
)
python3 -m vegarevive --help >/dev/null
python3 -m control.powerplay --help >/dev/null
printf '%s\n' 'PASS: offline verification. Hardware execution and performance remain separate.'
