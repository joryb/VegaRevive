"""Check that implementation claims reference tracked source and test files."""

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STATES = {"IMPLEMENTED", "PARTIAL", "EXPERIMENTAL", "BLOCKED_HARDWARE", "NOT_IMPLEMENTED", "FAILED_VALIDATION"}


def validate(path, collection):
    data = json.loads((ROOT / path).read_text())
    rows = data[collection]
    if data["schema_version"] != 1 or not rows:
        raise ValueError(f"{path}: unsupported schema or no entries")
    keys = {row["id"] for row in rows}
    if len(keys) != len(rows):
        raise ValueError(f"{path}: duplicate IDs")
    for row in rows:
        name = row["id"]
        if row["status"] not in STATES or not row["evidence"]:
            raise ValueError(f"{name}: invalid coverage state or missing evidence")
        for candidate in row["source_files"] + row["tests"]:
            target = (ROOT / candidate).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                raise ValueError(f"{name}: missing local file {candidate}")
        if row["status"] == "IMPLEMENTED" and (
                not row["tests"] or not any(re.search(r"\.(py|sh|cpp)$", s) for s in row["source_files"])):
            raise ValueError(f"{name}: implementation requires source code and tests")
        deps = row.get("dependencies", [])
        if name in deps or set(deps) - keys:
            raise ValueError(f"{name}: invalid dependencies")
    return rows


if __name__ == "__main__":
    baseline = validate("docs/phase2-coverage.json", "requirements")
    if {row["section"] for row in baseline} != set(range(1, 26)):
        raise ValueError("Phase 2 coverage must include all 25 sections")
    implementation = validate("docs/phase3-tasks.json", "tasks")
    print(f"Validated {len(baseline)} Phase 2 coverage rows and {len(implementation)} Phase 3 tasks.")
    if (ROOT / "docs/phase5-tasks.json").is_file():
        phase5 = validate("docs/phase5-tasks.json", "tasks")
        expected = {"5": set(range(14)), "5B": set(range(1, 22))}
        for phase, sections in expected.items():
            if {r["section"] for r in phase5 if r["phase"] == phase} != sections:
                raise ValueError(f"Phase {phase} coverage is incomplete")
        print(f"Validated {len(phase5)} Phase 5A/5B task rows.")
