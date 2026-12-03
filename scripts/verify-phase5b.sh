#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
python3 -m unittest discover -s tests -p test_phase5.py -v
python3 -m drivers.windows report >/dev/null
python3 -m validation.research_queue windows | cmp - benchmarks/phase5b/qualification-queue.json
if command -v pwsh >/dev/null; then
    pwsh -NoLogo -NoProfile -File tests/windows-diagnostics-smoke.ps1
fi
