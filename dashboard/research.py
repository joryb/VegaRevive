"""Read-only project results and runtime readiness for the local control center."""
import json
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]


def snapshot():
    if os.name == "posix":
        from validation.readiness import inspect as readiness
        platform = readiness()
    else:
        platform = {"status": "NOT_RUN", "scope": "use imported Windows diagnostics"}
    def document(path):
        full = ROOT / path
        if full.is_file():
            return json.loads(full.read_text())
        return {"status": "NOT_RUN"}
    return {"scope": "read_only_research", "hardware_qualification": "BLOCKED",
            "platform": platform,
            "branches": document("firmware/branches/catalog.json")["branches"],
            "benchmarks": document("benchmarks/phase5/STATUS.json"),
            "windows": document("benchmarks/phase5b/compatibility-matrix.json"),
            "optimization": document("benchmarks/phase5/optimization-replay.json"),
            "recovery": {"status": "NOT_RUN", "requirement": "board-specific backup and separate physical recovery verification"},
            "active_physical_profile": "UNKNOWN"}
