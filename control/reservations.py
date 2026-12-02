"""Cooperative local GPU reservations under a serialized workspace lock."""

import json
import secrets

from .schedule import assign
from .sysfs import ControlError
from .trial import lock, record

FILE = "reservations.json"


def load(directory):
    manifest = directory / FILE
    return json.loads(manifest.read_text()) if manifest.exists() else {}


def reserve(directory, devices, jobs):
    if not jobs:
        raise ValueError("at least one job is required")
    with lock(directory):
        saved = load(directory)
        existing = {row["job"] for rows in saved.values() for row in rows}
        if any(job.get("job") in existing for job in jobs):
            raise ControlError("a job already has a reservation")
        used = {row["bdf"] for rows in saved.values() for row in rows}
        reserved_cards = {row["fingerprint"] for rows in saved.values() for row in rows}
        available = [gpu for gpu in devices if gpu.get("fingerprint") not in reserved_cards]
        plan = assign(available, jobs, occupied=used)
        if any(row["status"] != "PLANNED" for row in plan):
            return {"status": "BLOCKED", "jobs": plan, "reservation_id": None}
        fingerprints = {gpu["identity"]["bdf"]: gpu["fingerprint"] for gpu in devices}
        for row in plan:
            row["fingerprint"] = fingerprints[row["bdf"]]
        identifier = secrets.token_hex(16)
        saved[identifier] = plan
        record(directory, FILE, saved)
        return {"status": "PASS", "reservation_id": identifier, "jobs": plan,
                "scope": "cooperative reservations"}


def release(directory, reservation_id):
    with lock(directory):
        saved = load(directory)
        if reservation_id not in saved:
            raise ControlError("reservation not found")
        removed = saved.pop(reservation_id)
        record(directory, FILE, saved)
        return {"status": "PASS", "released": removed}
