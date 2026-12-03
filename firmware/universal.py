"""Compare native identity compatibility options without emitting a firmware image."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from .parser.__main__ import read_rom, identity
from .parser import RomError, analyze_rom
from .research import graph, sealed

MODES = ("UNIVERSAL-NATIVE", "UNIVERSAL-COMPUTE", "UNIVERSAL-DISPLAY", "UNIVERSAL-MULTI")


def plan(raw, source, donor_raw, donor, mode):
    if mode not in MODES or any((image["vendor_id"], image["device_id"]) != (0x1002, 0x6860)
                               for image in identity(source)["pci_images"]):
        raise RomError("Universal planning requires a native MI25 base and known mode")
    if sha256(raw).hexdigest() != source["sha256"] or sha256(donor_raw).hexdigest() != donor["sha256"]:
        raise RomError("parsed report digest differs from bytes")
    if analyze_rom(raw) != source or analyze_rom(donor_raw) != donor:
        raise RomError("report structures differ from source bytes")
    def display(report):
        return next(t for t in report["atom"]["data_tables"] if t["name"]=="displayobjectinfo")
    before, after = display(source), display(donor)
    a,b = before["fields"]["supported_devices"],after["fields"]["supported_devices"]
    proposal = {"field":"displayobjectinfo/supported_devices", "offset":a["offset"],"length":a["size"],
                "revision":before["revision"], "donor_revision":after["revision"],
                "original_bytes":raw[a["offset"]:a["offset"]+a["size"]].hex(),
                "replacement_bytes":donor_raw[b["offset"]:b["offset"]+b["size"]].hex(),
                "classification":"REJECTED", "reason":"mask alone lacks validated paths, encoder, AUX and board routing",
                "windows_behavior":"UNKNOWN", "linux_behavior":"UNKNOWN", "apply_enabled":False,
                "evidence":"firmware/analysis/phase3/rea-gop-followup.json"}
    result = {"schema":1,"mode":mode,"source_sha256":source["sha256"],"donor_sha256":donor["sha256"],
              "identity_policy":"retain native 1002:6860", "proposals":[proposal],
              "minimum_proven_changes":[],
              "dependencies":graph(source,["identity","minidp","gop"],{"wx":donor}),
              "qualification":"BLOCKED","flashable":False,
              "hardware_tests":["signed native matching package","driver initialization","headless device correctness",
                                "Linux regression","physical display if requested","SPI recovery"],
              "rollback":"Input bytes retained; proposed mask reversal uses the recorded original bytes."}
    result["manifest_sha256"]=sealed(result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path); p.add_argument("donor",type=Path);p.add_argument("--mode",choices=MODES,default=MODES[0])
    a=p.parse_args()
    try:
        raw,source=read_rom(a.source);d_raw,donor=read_rom(a.donor)
        print(json.dumps(plan(raw,source,d_raw,donor,a.mode),indent=2))
    except (OSError, ValueError, KeyError, StopIteration) as exc:
        p.exit(2,f"Universal compatibility: {exc}\n")


if __name__=="__main__": main()
