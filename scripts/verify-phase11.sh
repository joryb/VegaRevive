#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase10.sh
python3 -m unittest discover -s tests -p 'test_phase11*.py' -v
for module in rocm.oci rocm.community rocm.community_runtime rocm.community_loader rocm.community_audit firmware.variants benchmarks.community; do
    python3 -m "$module" --help >/dev/null
done
python3 scripts/validate-phase11.py
