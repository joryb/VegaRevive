"""Run registered development workloads with local logs and bounded lifetimes."""

import argparse
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
from time import monotonic, sleep

from .trial import record

ROOT = Path(__file__).resolve().parents[1]
MAX_LOG = 1024 * 1024


@dataclass(frozen=True)
class Workload:
    argv: tuple[str, ...]
    timeout: int
    scope: str = "cpu"


REGISTRY = {
    "vulkan-cpu-correctness": Workload((str(ROOT / "kernels/run-vulkan-probe.sh"), "--cpu-fixture"), 90),
}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def terminate(process):
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        process.wait(timeout=2)
        return
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=2)


class JobQueue:
    def __init__(self, directory, registry=None):
        if os.getuid() == 0 or os.geteuid() == 0:
            raise ValueError("run the workload manager as an unprivileged user")
        self.directory = directory
        self.registry = REGISTRY if registry is None else registry
        self.jobs = {}
        self.pending = deque()
        self.directory.mkdir(mode=0o700)

    def submit(self, name):
        if name not in self.registry or self.registry[name].scope != "cpu":
            raise ValueError("no registered CPU workload with that name")
        if len(self.jobs) >= 32:
            raise ValueError("run is limited to 32 jobs")
        job_id = str(len(self.jobs) + 1)
        self.jobs[job_id] = {"id": job_id, "workload": name, "status": "QUEUED",
                             "scope": "cpu_only", "queued": stamp(), "log": f"job-{job_id}.log"}
        self.pending.append(job_id)
        self.save()
        return job_id

    def save(self):
        record(self.directory, "jobs.json", {"schema_version": 1, "jobs": list(self.jobs.values())})

    def run(self, canceled):
        while self.pending:
            row = self.jobs[self.pending.popleft()]
            if canceled():
                row.update(status="CANCELED", finished=stamp())
            else:
                self.run_one(row, canceled)
            self.save()
        return list(self.jobs.values())

    def run_one(self, row, canceled):
        spec = self.registry[row["workload"]]
        row.update(status="RUNNING", started=stamp(), argv=list(spec.argv), timeout_seconds=spec.timeout)
        self.save()
        started = monotonic()
        with (self.directory / row["log"]).open("xb") as log:
            try:
                process = subprocess.Popen(spec.argv, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log,
                                           stderr=subprocess.STDOUT, start_new_session=True)
            except OSError as exc:
                row.update(status="FAIL", reason=str(exc), finished=stamp())
                return
            try:
                while process.poll() is None:
                    if canceled():
                        row["status"] = "CANCELED"
                        break
                    if monotonic() - started >= spec.timeout:
                        row["status"] = "TIMEOUT"
                        break
                    if os.fstat(log.fileno()).st_size >= MAX_LOG:
                        row.update(status="FAIL", reason="job exceeded log budget")
                        break
                    sleep(0.1)
            finally:
                terminate(process)
            if row["status"] == "RUNNING":
                row["status"] = {0: "PASS", 2: "BLOCKED"}.get(process.returncode, "FAIL")
            row.update(finished=stamp(), exit_code=process.returncode,
                       duration_seconds=round(monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new private report directory")
    parser.add_argument("jobs", nargs="+", choices=sorted(REGISTRY))
    args = parser.parse_args()
    stop = False

    def cancel(signum, frame):
        nonlocal stop
        stop = True

    for kind in (signal.SIGTERM, signal.SIGINT):
        signal.signal(kind, cancel)
    try:
        queue = JobQueue(args.output)
        for job in args.jobs:
            queue.submit(job)
        results = queue.run(lambda: stop)
        print(json.dumps(results, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Job manager: {exc}\n")
    if any(row["status"] != "PASS" for row in results):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
