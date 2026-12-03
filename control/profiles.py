"""Offline profile review. Supplied certification claims never admit hardware writes."""

from pathlib import Path
import hashlib
import re

from .admission import bounded_bytes, regular_file, strict_json

NAMES = ("Factory", "Eco", "Balanced", "Compute", "Memory", "Performance", "Custom")
DIGEST = re.compile(r"[a-f0-9]{64}")


def reviewed_profile(fingerprint, name, evidence_path: Path):
    if name not in NAMES or not isinstance(fingerprint, str) or not DIGEST.fullmatch(fingerprint):
        raise ValueError("unknown profile name or invalid physical-card fingerprint")
    with regular_file(evidence_path) as handle:
        raw = bounded_bytes(handle)
    evidence = strict_json(raw)
    if evidence.get("fingerprint") != fingerprint or evidence.get("hardware") != "physical":
        raise ValueError("matching physical-card evidence required")
    digest = evidence.get("firmware_sha256")
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise ValueError("verified firmware digest required")
    settings = evidence.get("settings")
    if not isinstance(settings, dict) or (name == "Factory" and settings):
        raise ValueError("Factory requires baseline settings and other profiles require a settings map")
    if set(settings) - {"power_cap_uW"} or (settings and
            (type(settings.get("power_cap_uW")) is not int or settings["power_cap_uW"] <= 0)):
        raise ValueError("unsupported persisted setting")
    stages = evidence.get("stages", {})
    required = ("initial", "short", "sustained", "thermal_equilibrium", "extended", "production")
    if (not isinstance(stages, dict) or any(stages.get(stage) != "PASS" for stage in required) or
            evidence.get("operator_reviewed") is not True):
        raise ValueError("every certification stage and operator review are required")
    return {"schema_version": 1, "name": name, "fingerprint": fingerprint,
            "settings": settings, "firmware_sha256": digest, "validation_status": "EXPERIMENTAL",
            "scope": "offline_only", "certification_claims": {stage: stages[stage] for stage in required},
            "evidence_sha256": hashlib.sha256(raw).hexdigest()}
