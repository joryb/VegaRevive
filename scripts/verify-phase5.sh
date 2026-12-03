#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
bash scripts/verify-phase4.sh
python3 -m control.evaluate benchmarks/phase5/optimization-fixture.json | cmp - benchmarks/phase5/optimization-replay.json
python3 -m validation.research_queue linux | cmp - benchmarks/phase5/qualification-queue.json
python3 -m firmware.branches list >/dev/null
if [[ -f firmware/reference/mi25-community.local.rom ]]; then
    python3 -m firmware.research profiles firmware/reference/mi25-community.local.rom --board 'D05133 community reference' | cmp - benchmarks/phase5/profiles.json
fi
