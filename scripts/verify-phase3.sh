#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
while IFS= read -r -d '' file; do
    bash -n -- "$file"
done < <(find . -name .git -prune -o -name .venv -prune -o -type f -name '*.sh' -print0)
python3 scripts/validate-tracking.py
python3 -m unittest discover -s tests -v
python3 -m firmware.knowledge | cmp - firmware/analysis/phase3/firmware-graph.json
