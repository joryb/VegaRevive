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

RESEARCH_TARGETS_W = (150,175,200,250,300)
RUNTIME_PROFILES = ('Stock','Efficiency','Balanced','Performance','Custom')


def runtime_preview(gpu, name='Stock', target_w=None):
    """Draft only. Reported ranges and user JSON never grant live admission."""
    if name not in RUNTIME_PROFILES:raise ValueError('unknown runtime profile')
    if name=='Stock' and target_w is not None:raise ValueError('Stock does not request a power change')
    if name!='Stock' and (type(target_w) is not int or target_w not in RESEARCH_TARGETS_W):
        raise ValueError('explicit research target required; no arbitrary operating limit')
    if name=='Stock':return {'profile':name,'status':'IMPLEMENTED_UNVERIFIED','settings':{},'hardware_write_authority':False,'action':'observe factory state'}
    readings=[monitor for monitor in gpu.get('hwmon',{}).values() if 'power1_cap' in monitor]
    from .sysfs import number
    reasons=[];settings={}
    if len(readings)!=1:reasons.append('one unambiguous power controller required')
    else:
        current,low,high=(number(readings[0].get(key)) for key in ('power1_cap','power1_cap_min','power1_cap_max'))
        requested=target_w*1_000_000
        if any(value is None for value in (current,low,high)) or not 0<low<=current<=high:
            reasons.append('valid current and driver-reported power bounds required')
        elif not low<=requested<=high:reasons.append('target outside reported limits')
        elif requested>current:reasons.append('existing live adapter admits reviewed reductions only; power increases are not implemented')
        else:settings={'power_cap_uW':requested,'original_power_cap_uW':current}
    reasons.append('separate administrator-bound admission and completed Stock/thermal evidence required')
    return {'profile':name,'research_target_W':target_w,'settings':settings,'status':'BLOCKED',
            'reasons':reasons,'hardware_write_authority':False,'safety_limits':'driver-reported bounds are not independently verified safe limits',
            'rollback':'existing control.trial journal and restoration checks remain mandatory'}
